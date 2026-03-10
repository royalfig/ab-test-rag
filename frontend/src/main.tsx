import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";
import {
  GrowthBookProvider,
  GrowthBook,
} from "@growthbook/growthbook-react";
import {
  growthbookTrackingPlugin,
  autoAttributesPlugin,
} from "@growthbook/growthbook/plugins";

const gb = new GrowthBook({
  apiHost: "https://cdn.growthbook.io",
  clientKey: "sdk-kgntzSP4DTb8jkrU",
  plugins: [
    // Sends experiment-viewed + feature-usage events to
    // GrowthBook's managed warehouse automatically
    growthbookTrackingPlugin(),
    // Enriches events with browser, session_id, etc.
    autoAttributesPlugin(),
  ],
});

// Load feature definitions from GrowthBook
gb.init();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <GrowthBookProvider growthbook={gb}>
      <App />
    </GrowthBookProvider>
  </StrictMode>,
);
