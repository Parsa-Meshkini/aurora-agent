import React, { Suspense, lazy } from "react";
import ReactDOM from "react-dom/client";
import "./index.css";
import App from "./App";

// The private dashboard is its own chunk, so visitors never download it.
const Insights = lazy(() => import("./components/Insights"));
const onInsights = /^\/insights\/?$/.test(window.location.pathname);

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    {onInsights ? (
      <Suspense fallback={null}>
        <Insights />
      </Suspense>
    ) : (
      <App />
    )}
  </React.StrictMode>
);
