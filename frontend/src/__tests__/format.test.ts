import { describe, expect, it } from "vitest";
import { formatCompactINR, formatINR, formatIST } from "../lib/format";

describe("format helpers", () => {
  it("formats INR values properly", () => {
    expect(formatINR(85000)).toContain("85,000");
    expect(formatCompactINR(12500000)).toBe("₹1.25 Cr");
    expect(formatCompactINR(250000)).toBe("₹2.50 L");
  });

  it("formats UTC ISO timestamps in IST", () => {
    const out = formatIST("2026-12-01T18:00:00Z");
    expect(out).toContain("IST");
    expect(out).toContain("11:30");
  });
});
