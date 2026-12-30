// Checks handlers, API routes and repositories whenever an agent creates or edits one, and adds what's
// wrong to the tool's result so the agent can fix it. The checks themselves are Python modules in
// backend/scripts.
import { execFile } from "node:child_process"
import { existsSync } from "node:fs"
import { readdir, stat } from "node:fs/promises"
import { isAbsolute, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const ROOT = fileURLToPath(new URL("../../../", import.meta.url))
const BACKEND = join(ROOT, "backend")
const CHECKS = [
  {
    module: "scripts.check_handlers",
    folders: ["lykke/application/commands", "lykke/application/queries"],
    files: /[\\/]lykke[\\/]application[\\/](commands|queries)[\\/].+\.py$/,
  },
  {
    module: "scripts.check_routes",
    folders: ["lykke/presentation/api/routers"],
    files: /[\\/]lykke[\\/]presentation[\\/]api[\\/]routers[\\/][^\\/]+\.py$/,
  },
  {
    module: "scripts.check_repositories",
    folders: ["lykke/application/repositories", "lykke/infrastructure/repositories"],
    files: /[\\/]lykke[\\/](application|infrastructure)[\\/]repositories[\\/][^\\/]+\.py$/,
  },
]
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

/** Files to check written since a moment, for shell commands, which don't say what they change. */
async function filesChangedSince(time: number) {
  const found = await Promise.all(
    CHECKS.flatMap((check) => check.folders).map(async (folder) => {
      const names = await readdir(join(BACKEND, folder), { recursive: true }).catch(() => [] as string[])
      const files = names.filter((name) => name.endsWith(".py")).map((name) => join(BACKEND, folder, name))
      const times = await Promise.all(files.map((file) => stat(file).then((info) => info.mtimeMs, () => 0)))
      return files.filter((_, index) => times[index] >= time)
    }),
  )
  return found.flat()
}

function run(python: string, module: string, files: string[]) {
  return new Promise<{ missing: boolean; failed: boolean; stdout: string; stderr: string }>((done) => {
    const options = { cwd: BACKEND, timeout: 15_000, env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" } }
    execFile(python, ["-m", module, ...files], options, (error, stdout, stderr) => {
      // A check prints every problem it finds, so failing without printing any means it broke.
      done({ missing: error?.code === "ENOENT", failed: !!error && !stdout.trim(), stdout, stderr })
    })
  })
}

async function runCheck(module: string, files: string[]) {
  if (files.length === 0) return ""
  // The backend is written for 3.14, and an older Python can't read all of its syntax.
  let result = await run("python3.14", module, files)
  if (result.missing || result.failed) result = await run("python3", module, files)
  if (result.missing) return `${module} didn't run: python3 wasn't found.`
  if (result.failed) return `${module} didn't run: ${result.stderr.trim() || "it took too long."}`
  return result.stdout.trim()
}

async function check(files: string[]) {
  const results = await Promise.all(
    CHECKS.map((item) => runCheck(item.module, files.filter((file) => item.files.test(file)))),
  )
  const problems = results.filter((result) => result !== "")
  if (problems.length === 0) return
  return [
    "The change was saved, but this doesn't follow the project's patterns:",
    "",
    problems.join("\n\n"),
    "",
    "Before you finish, fix what your change added or touches. If a problem was there before and has nothing to do with your change, leave it and mention it to the user. If the rest of the change is still to come, continue; this runs again on the next edit.",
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
            ? await filesChangedSince(time)
            : event.status === "completed" && FILE_TOOLS.has(event.tool)
              ? changedFiles(event)
              : []
        for (const file of changed) {
          const path = isAbsolute(file) ? file : resolve(directory, file)
          if (CHECKS.some((item) => item.files.test(path))) files.add(path)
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
