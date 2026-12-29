import { render } from "@solidjs/testing-library";
import { describe, expect, it, vi } from "vitest";
import MeIndexPage from "./Index";

const navigate = vi.fn();

vi.mock("@solidjs/router", () => ({
  Navigate: (props: { href: string }) => {
    navigate(props.href);
    return null;
  },
}));

describe("/me entry route", () => {
  it("redirects to /me/today", () => {
    render(() => <MeIndexPage />);

    expect(navigate).toHaveBeenCalledExactlyOnceWith("/me/today");
  });
});
