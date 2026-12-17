// @vitest-environment jsdom
import { it, expect } from "vitest";
import { render } from "@testing-library/react";
import { Status } from "../src/features/executions/Runs";
it("renders server status", () => {
  expect(
    render(<Status value="SUCCEEDED" />).getByText("SUCCEEDED").className,
  ).toContain("SUCCEEDED");
});
