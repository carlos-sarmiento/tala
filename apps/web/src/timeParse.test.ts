import { describe, expect, it } from "vitest";
import { parseFlexibleTime } from "./timeParse";

describe("parseFlexibleTime", () => {
  it("accepts bare hours", () => {
    expect(parseFlexibleTime("7")).toBe("07:00");
    expect(parseFlexibleTime("07")).toBe("07:00");
    expect(parseFlexibleTime("23")).toBe("23:00");
    expect(parseFlexibleTime("0")).toBe("00:00");
  });

  it("accepts compact digit forms", () => {
    expect(parseFlexibleTime("730")).toBe("07:30");
    expect(parseFlexibleTime("0730")).toBe("07:30");
    expect(parseFlexibleTime("1930")).toBe("19:30");
    expect(parseFlexibleTime("0005")).toBe("00:05");
  });

  it("accepts separated forms", () => {
    expect(parseFlexibleTime("07:30")).toBe("07:30");
    expect(parseFlexibleTime("7:30")).toBe("07:30");
    expect(parseFlexibleTime("7.30")).toBe("07:30");
    expect(parseFlexibleTime("9:05")).toBe("09:05");
  });

  it("applies am/pm with optional space and punctuation", () => {
    expect(parseFlexibleTime("7:30am")).toBe("07:30");
    expect(parseFlexibleTime("7:30 am")).toBe("07:30");
    expect(parseFlexibleTime("7 am")).toBe("07:00");
    expect(parseFlexibleTime("7:30pm")).toBe("19:30");
    expect(parseFlexibleTime("730pm")).toBe("19:30");
    expect(parseFlexibleTime("12am")).toBe("00:00");
    expect(parseFlexibleTime("12pm")).toBe("12:00");
    expect(parseFlexibleTime("12:15 a.m.")).toBe("00:15");
  });

  it("rejects unparseable or out-of-range input", () => {
    expect(parseFlexibleTime("")).toBeNull();
    expect(parseFlexibleTime("   ")).toBeNull();
    expect(parseFlexibleTime("abc")).toBeNull();
    expect(parseFlexibleTime("25:00")).toBeNull();
    expect(parseFlexibleTime("7:60")).toBeNull();
    expect(parseFlexibleTime("13pm")).toBeNull();
    expect(parseFlexibleTime("0am")).toBeNull();
    expect(parseFlexibleTime("99999")).toBeNull();
  });
});
