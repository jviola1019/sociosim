import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./app.tsx";
import "./style.css";

// What the keyboard does shows at once; only the pointer gets transitions.
const page = document.documentElement;
addEventListener("keydown", () => page.classList.add("instant"), true);
addEventListener("pointerdown", () => page.classList.remove("instant"), true);

createRoot(document.getElementById("root") as HTMLElement).render(<StrictMode><App /></StrictMode>);
