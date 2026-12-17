import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { cache } from "./services/api";
import { Login } from "./features/auth/Login";
import { Vault } from "./features/credentials/Vault";
import { Runs } from "./features/executions/Runs";
import { lazy, Suspense } from "react";
import { Shell, Home } from "./pages/Home";
import "@fontsource-variable/inter";
import "./style.css";
import { Templates, Preferences } from "./pages/Library";
document.documentElement.dataset.theme =
  localStorage.getItem("theme") || "light";
const Editor = lazy(async () => ({
  default: (await import("./features/editor/Editor")).Editor,
}));
const authenticated = !!sessionStorage.getItem("session");
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={cache}>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={authenticated ? <Shell /> : <Navigate to="/login" />}>
          <Route path="executions/:id?" element={<Runs />} />
          <Route path="credentials" element={<Vault />} />
          <Route path="templates" element={<Templates />} />
          <Route path="settings" element={<Preferences />} />
          <Route index element={<Home />} />
        </Route>
        <Route
          path="/editor/:id"
          element={
            authenticated ? (
              <Suspense fallback={<p>Loading editor…</p>}>
                <Editor />
              </Suspense>
            ) : (
              <Navigate to="/login" />
            )
          }
        />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </BrowserRouter>
  </QueryClientProvider>,
);
