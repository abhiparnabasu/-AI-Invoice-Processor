
const vscode = require("vscode");
const crypto = require("node:crypto");

function activate(context) {
  const provider = {
    resolveWebviewView(view) {
      view.webview.options = { enableScripts: false };
      view.webview.html = getHtml(view.webview);
    },
  };

  context.subscriptions.push(
    vscode.window.registerWebviewViewProvider("ambientMotion.panel", provider),
  );
}

function getHtml(webview) {
  const nonce = crypto.randomBytes(16).toString("base64");
  const csp = webview.cspSource;

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src ${csp} 'nonce-${nonce}';">
  <title>Ambient Motion</title>
  <style nonce="${nonce}">
    :root {
      color-scheme: dark;
      font-family: var(--vscode-font-family);
      color: var(--vscode-foreground);
      background: var(--vscode-sideBar-background);
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      overflow: hidden;
      background:
        radial-gradient(ellipse at 50% 45%, color-mix(in srgb, var(--vscode-textLink-foreground) 12%, transparent), transparent 68%),
        var(--vscode-sideBar-background);
    }

    .scene {
      position: relative;
      width: min(100%, 300px);
      aspect-ratio: 1;
      overflow: hidden;
      border: 1px solid color-mix(in srgb, var(--vscode-foreground) 12%, transparent);
      border-radius: 50%;
      background: linear-gradient(145deg, #10243b, #15152c 58%, #30204a);
      box-shadow: 0 0 48px color-mix(in srgb, var(--vscode-textLink-foreground) 13%, transparent);
      isolation: isolate;
    }

    .glow, .orbit, .star {
      position: absolute;
      pointer-events: none;
    }

    .glow {
      width: 76%;
      aspect-ratio: 1;
      border-radius: 50%;
      filter: blur(28px);
      opacity: .58;
      animation: drift 16s ease-in-out infinite alternate;
    }

    .glow-one {
      left: -18%;
      top: 8%;
      background: #368fbd;
    }

    .glow-two {
      right: -24%;
      bottom: 1%;
      background: #a45bce;
      animation-delay: -8s;
      animation-duration: 20s;
    }

    .glow-three {
      left: 28%;
      bottom: -42%;
      width: 70%;
      background: #e2a264;
      opacity: .28;
      animation-delay: -4s;
      animation-duration: 23s;
    }

    .orbit {
      inset: 14%;
      border: 1px solid rgb(255 255 255 / 18%);
      border-radius: 50%;
      transform: rotate(-24deg) scaleY(.62);
      animation: orbit 32s linear infinite;
    }

    .orbit::after {
      content: "";
      position: absolute;
      top: 11%;
      left: 14%;
      width: 7px;
      aspect-ratio: 1;
      border-radius: 50%;
      background: #d7ecff;
      box-shadow: 0 0 12px 3px #8acbff;
    }

    .core {
      position: absolute;
      inset: 29%;
      border-radius: 50%;
      background: radial-gradient(circle at 35% 30%, #9ed5e9, #557bba 45%, #46386d 78%);
      box-shadow: inset -14px -9px 22px rgb(6 10 26 / 48%), 0 0 32px rgb(108 174 255 / 30%);
      animation: breathe 6s ease-in-out infinite;
    }

    .star {
      width: 2px;
      aspect-ratio: 1;
      border-radius: 50%;
      background: white;
      box-shadow: 0 0 6px 1px rgb(255 255 255 / 70%);
      animation: twinkle 4s ease-in-out infinite alternate;
    }

    .star-one { top: 25%; left: 28%; }
    .star-two { top: 36%; right: 23%; animation-delay: -1s; }
    .star-three { bottom: 25%; left: 35%; animation-delay: -2.5s; }
    .star-four { bottom: 32%; right: 29%; animation-delay: -3s; }

    .caption {
      margin: 22px 0 0;
      color: var(--vscode-descriptionForeground);
      font-size: 11px;
      letter-spacing: .12em;
      text-align: center;
      text-transform: uppercase;
    }

    @keyframes drift {
      from { transform: translate(-8%, -5%) scale(.9); }
      to { transform: translate(12%, 9%) scale(1.12); }
    }

    @keyframes orbit {
      to { transform: rotate(336deg) scaleY(.62); }
    }

    @keyframes breathe {
      50% { transform: scale(1.05); filter: brightness(1.16); }
    }

    @keyframes twinkle {
      from { opacity: .25; transform: scale(.7); }
      to { opacity: 1; transform: scale(1.4); }
    }

    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        animation-duration: .01ms !important;
        animation-iteration-count: 1 !important;
        scroll-behavior: auto !important;
      }
    }
  </style>
</head>
<body>
  <main aria-label="Animated ambient night sky">
    <div class="scene" role="img" aria-label="A softly glowing planet with drifting aurora, orbit, and stars">
      <div class="glow glow-one"></div>
      <div class="glow glow-two"></div>
      <div class="glow glow-three"></div>
      <div class="orbit"></div>
      <div class="core"></div>
      <div class="star star-one"></div>
      <div class="star star-two"></div>
      <div class="star star-three"></div>
      <div class="star star-four"></div>
    </div>
    <p class="caption">A little space to think</p>
  </main>
</body>
</html>`;
}

function deactivate() {}

module.exports = { activate, deactivate };
