import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { installAuthFetchInterceptor } from "./api/authClient";
import App from "./App.tsx";
import "./index.css";

installAuthFetchInterceptor();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
