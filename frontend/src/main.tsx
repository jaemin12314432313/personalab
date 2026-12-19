import { mountMockup } from "./mockup/MockupApp";
import "./mockup/mockup.css";
import "./mockup/marketing.css";
import "./mockup/workspace.css";
import "./mockup/editorial.css";
import "./mockup/workflow.css";
import "./mockup/setup-layout.css";
import "./mockup/execution-compact.css";
import "./mockup/app-notifications.css";
import "./mockup/workspace-shell.css";
import "./mockup/studio-shell.css";
import "./mockup/studio-topbar.css";
import "./mockup/redesign.css";
import "./mockup/studio-views.css";
import "./mockup/workspace-reference.css";
import "./mockup/live-stage-layout.css";
import "./mockup/source-connection-layout.css";
import "./mockup/source-review-layout.css";
import "./mockup/audience-definition-layout.css";
import "./mockup/scope-layout.css";
import "./mockup/global-font.css";
import "./mockup/studio-design.css";
import "./mockup/studio-results.css";

const root = document.getElementById("root");
if (!root) throw new Error("Root element not found");
if (new URLSearchParams(location.search).get("sample") === "marketlog") {
  void import("./mockup/MarketLogSample").then(({loadMarketLogSample})=>loadMarketLogSample())
    .then(recording=>mountMockup(root,recording))
    .catch(error=>{
      console.error(error);
      root.innerHTML='<p role="alert">샘플을 열 수 없어요. <button>다시 불러오기</button></p>';
      root.querySelector('button')!.onclick=()=>location.reload();
    });
} else {
  mountMockup(root);
}

