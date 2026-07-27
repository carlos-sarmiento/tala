import { describe, expect, it } from "vitest";
import { problemMessage } from "./api";

describe("API errors", () => {
  it("renders FastAPI validation arrays as useful field messages", () => {
    expect(problemMessage([
      { loc: ["body", "name"], msg: "Field required" },
      { loc: ["body", "active_weekdays"], msg: "must contain at least one day" },
    ], "fallback")).toBe("name: Field required; active_weekdays: must contain at least one day");
  });
});
