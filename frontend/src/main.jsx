import React from "react";
import ReactDOM from "react-dom/client";
import "antd/dist/reset.css";
import "./i18n";
import "./styles/theme.css";
import App from "./App.jsx";

// Ant Design's theme is applied where Ant Design is used (src/antdTheme.js, RolloutSlider),
// so its runtime is not part of the first download.
ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
