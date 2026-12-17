// @vitest-environment jsdom
import { it, expect } from "vitest";
import { render, fireEvent, screen } from "@testing-library/react";
import { Login } from "../src/features/auth/Login";
it("opens registration", () => {
  render(<Login />);
  fireEvent.click(screen.getByText("Create an account"));
  expect(screen.getByLabelText("Display name")).toBeTruthy();
});
