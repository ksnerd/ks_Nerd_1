/**
 * Embeddable search widget for kirche-leipzig.de
 *
 * Usage: Add this to any page:
 *   <div id="kirche-suche"></div>
 *   <script src="https://YOUR_SERVER:8000/static/embed.js"></script>
 *
 * Or with custom API URL:
 *   <script src="..." data-api="https://YOUR_SERVER:8000"></script>
 */
(function () {
    "use strict";

    // Determine API base from script tag or default
    const scripts = document.getElementsByTagName("script");
    const currentScript = scripts[scripts.length - 1];
    const apiBase =
        currentScript.getAttribute("data-api") ||
        currentScript.src.replace(/\/static\/embed\.js.*$/, "");

    // Find or create container
    let container = document.getElementById("kirche-suche");
    if (!container) {
        container = document.createElement("div");
        container.id = "kirche-suche";
        currentScript.parentNode.insertBefore(container, currentScript);
    }

    // Create iframe pointing to the widget page
    const iframe = document.createElement("iframe");
    iframe.src = `${apiBase}/widget?api=${encodeURIComponent(apiBase)}`;
    iframe.style.cssText =
        "width:100%;min-height:500px;border:none;border-radius:8px;";
    iframe.setAttribute("title", "Kirche Leipzig – Semantische Suche");
    iframe.setAttribute("loading", "lazy");

    // Auto-resize iframe based on content
    window.addEventListener("message", function (e) {
        if (e.data && e.data.type === "kirche-search-resize") {
            iframe.style.height = e.data.height + "px";
        }
    });

    container.appendChild(iframe);
})();
