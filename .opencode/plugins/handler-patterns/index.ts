// Checks command and query handlers whenever an agent creates or edits one, and adds what's
// wrong to the tool's result so the agent can fix it. The checks themselves are in
// backend/scripts/check_handlers.py.
import { execFile } from "node:child_process"
import { existsSync } from "node:fs"
import { readdir, stat } from "node:fs/promises"
import { isAbsolute, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const ROOT = fileURLToPath(new URL("../../../", import.meta.url))
const CHECKER = join(ROOT, "backend/scripts/check_handlers.py")
const HANDLER = /[\\/]lykke[\\/]application[\\/](commands|queries)[\\/].+\.py$/
const FILE_TOOLS = new Set(["edit", "write", "patch"])

type Content = { type: string; [key: string]: unknown }
type Result = { output?: unknown; content?: string | readonly Content[]; metadata?: Record<string, unknown> }
type Call = { tool: string; id: string; sessionID: string; codemode: boolean; input: unknown }
type Finished = Call & ({ status: "completed"; result: Result } | { status: "error" })
type Context = {
  location: { directory: string }
  tool: {
    hook(name: "execute.before", callback: (event: Call) => void): Promise<unknown>
    hook(name: "execute.after", callback: (event: Finished) => Promise<void>): Promise<unknown>
  }
}

/** The files a file tool changed: its input names them, and its result has their full paths. */
function changedFiles(event: Call & { result: Result }) {
  const input = (event.input ?? {}) as { path?: string; patchText?: string }
  const files = (event.result.metadata?.files ?? []) as { file?: string }[]
  const moved = [...(input.patchText ?? "").matchAll(/^\*\*\* Move to: (.+)$/gm)].map((match) => match[1].trim())
  return [...files.map((item) => item.file), input.path, ...moved].filter((file) => typeof file === "string")
}

/** Handlers written since a moment, for shell commands, which don't say what they change. */
async function handlersChangedSince(directory: string, time: number) {
  const application = join(directory, "backend/lykke/application")
  const found = await Promise.all(
    ["commands", "queries"].map(async (folder) => {
      const names = await readdir(join(application, folder), { recursive: true }).catch(() => [] as string[])
      const files = names.filter((name) => name.endsWith(".py")).map((name) => join(application, folder, name))
      const times = await Promise.all(files.map((file) => stat(file).then((info) => info.mtimeMs, () => 0)))
      return files.filter((_, index) => times[index] >= time)
    }),
  )
  return found.flat()
}

function run(python: string, files: string[]) {
  return new Promise<{ missing: boolean; failed: boolean; stdout: string; stderr: string }>((done) => {
    execFile(python, ["-I", CHECKER, ...files], { timeout: 15_000 }, (error, stdout, stderr) => {
      // The checker prints every problem it finds, so failing without printing any means it broke.
      done({ missing: error?.code === "ENOENT", failed: !!error && !stdout.trim(), stdout, stderr })
    })
  })
}

async function check(files: string[]) {
  // The backend is written for 3.14, and an older Python can't read all of its syntax.
  let result = await run("python3.14", files)
  if (result.missing || result.failed) result = await run("python3", files)
  if (result.missing) return "The handler pattern check didn't run: python3 wasn't found."
  if (result.failed) return `The handler pattern check didn't run: ${result.stderr.trim() || "it took too long."}`
  if (!result.stdout.trim()) return
  return [
    "The change was saved, but these handlers don't follow the project's patterns:",
    "",
    result.stdout.trim(),
    "",
    "Fix these before you finish. If the rest of the change is still to come, continue; this runs again on the next edit.",
  ].join("\n")
}

export default {
  id: "lykke.handler-patterns",
  async setup(ctx: Context) {
    const started = new Map<string, number>()
    // Files still to check, by session. Calls made inside a script only return to that script,
    // so their files wait until the script itself is done and the agent sees the result.
    const pending = new Map<string, Set<string>>()

    await ctx.tool.hook("execute.before", (event) => {
      if (event.tool === "shell") started.set(event.id, Date.now())
    })

    await ctx.tool.hook("execute.after", async (event) => {
      try {
        const { directory } = ctx.location
        const files = pending.get(event.sessionID) ?? new Set<string>()
        const time = started.get(event.id)
        started.delete(event.id)

        const changed =
          time !== undefined
            ? await handlersChangedSince(ROOT, time)
            : event.status === "completed" && FILE_TOOLS.has(event.tool)
              ? changedFiles(event)
              : []
        for (const file of changed) {
          const path = isAbsolute(file) ? file : resolve(directory, file)
          if (HANDLER.test(path)) files.add(path)
        }
        if (files.size === 0) return
        pending.set(event.sessionID, files)
        if (event.codemode || event.status !== "completed") return

        pending.delete(event.sessionID)
        const existing = [...files].filter((file) => existsSync(file))
        const message = existing.length > 0 ? await check(existing) : undefined
        if (!message) return
        const { content, output } = event.result
        const shown: readonly Content[] =
          typeof content === "string"
            ? [{ type: "text", text: content }]
            : content?.length
              ? content
              : [{ type: "text", text: typeof output === "string" ? output : JSON.stringify(output ?? "") }]
        event.result = { ...event.result, content: [...shown, { type: "text", text: message }] }
      } catch (error) {
        // A broken check must never break the edit itself.
        console.error("handler-patterns:", error)
      }
    })
  },
}
