import { useState } from "react";
import { z } from "zod";
import { api } from "../../services/api";
import { Workflow, ArrowRight } from "lucide-react";
export function Brand() {
  return (
    <strong className="brand">
      <Workflow size={30} />
      FlowForge
    </strong>
  );
}
export function Login() {
  const [register, switchMode] = useState(false),
    [error, report] = useState("");
  return (
    <main className="auth">
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          const body = Object.fromEntries(new FormData(e.currentTarget));
          if (!z.email().safeParse(body.email).success)
            return report("Enter a valid email address");
          try {
            const data = await api<{ access_token: string }>(
              "auth/" + (register ? "register" : "login"),
              "POST",
              body,
            );
            sessionStorage.setItem("session", data.access_token);
            location.assign("/");
          } catch (err) {
            report((err as Error).message);
          }
        }}
      >
        <Brand />
        <h1>{register ? "Create your account" : "Welcome back"}</h1>
        {register && (
          <label>
            Display name
            <input name="display_name" required maxLength={80} />
          </label>
        )}
        <label>
          Email
          <input type="email" name="email" required autoComplete="email" />
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            placeholder="At least 10 characters"
            minLength={10}
            maxLength={128}
            required
            autoComplete={register ? "new-password" : "current-password"}
          />
        </label>
        <span role="alert">{error}</span>
        <button className="primary w-full">
          {register ? "Create account" : "Sign in"}
          <ArrowRight size={16} />
        </button>
        <button
          type="button"
          className="plain w-full"
          onClick={() => {
            switchMode(!register);
            report("");
          }}
        >
          {register ? "Back to sign in" : "Create an account"}
        </button>
      </form>
    </main>
  );
}
