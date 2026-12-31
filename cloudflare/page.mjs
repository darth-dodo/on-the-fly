// What a visitor gets when the server does not answer. Nothing in it may be loaded from the server, so the picture
// is drawn here. Colours, type and layout are those of game/error.html. See docs/DESIGN.md
// shortcut: light or dark follows the device, not the button in the game, which would need a script.
export default `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The game is not answering | On the Fly</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%23578f8b'/%3E%3Cpath fill='%23e0a432' d='M12 24h40v18c0 8-6 14-12 19-5 4-11 4-16 0-6-5-12-11-12-19z'/%3E%3Crect x='8' y='32' width='48' height='12' rx='4' fill='%23e0a432'/%3E%3Cpath fill='%23c1831f' d='M48 28h4v14c0 8-6 14-12 19 5-8 8-15 8-23z'/%3E%3Cpath fill='%23123a5c' d='M12 20h8l-4 12h-4z'/%3E%3Cpath fill='%23f6ead0' d='M16 36h12v4H16zM36 36h12v4H36z'/%3E%3Cpath fill='%2314203a' d='M20 36h4v4h-4zM40 36h4v4h-4z'/%3E%3Cpath fill='%2314203a' d='M24 48h12l5-3v3l-4 4H26z'/%3E%3Cpath fill='%2315151d' d='M14 18C16 6 20 0 27 0c4 0 6 2 9 2s4-1 7 0c6 2 7 10 7 22z'/%3E%3Cpath fill='%23a13a2b' d='M13 12l38 6v8l-39-6z'/%3E%3Cpath fill='%2315151d' d='M0 18c6-1 12 0 18 1l32 5c7 1 12 3 14 6-4 3-16 3-26 1-9-2-14-6-22-8-8 0-15-2-16-5z'/%3E%3C/svg%3E">
<style>
:root {
  color-scheme: light dark;
  --navy: #14203a; --mustard: #e0a432; --cream: #f6ead0;
  --ground: var(--cream); --ink: var(--navy); --edge: var(--navy);
  --sky1: #f8dc9c; --sky2: #efb52f; --sky3: #d97b38; --sky4: #a13a2b; --cloud: #a13a2b; --cloud2: #f6ead0;
  --far: #5f9d94; --near: #1d5a59; --track: #14203a; --rail: #5f9d94; --floor: #f3cf86; --rim: #f6ead0; --joint: #e0a432; --post: #14203a;
  --poster: Futura, "Century Gothic", "Gill Sans", "Trebuchet MS", sans-serif;
}
.lit { display: none; }
@media (prefers-color-scheme: dark) {
  :root { --ground: #123c40; --ink: var(--cream); --edge: var(--mustard);
    --sky1: #14203a; --sky2: #1a2f4b; --sky3: #1d4353; --sky4: #1d5a59; --cloud: #1d4353; --cloud2: #1d5a59;
    --far: #123c40; --near: #0d2a30; --track: #0b1326; --rail: #5f9d94; --floor: #1d5a59; --rim: #5f9d94; --joint: #174b4d; --post: #7fb5ab; }
  .sun { display: none; }
  .lit { display: inline; }
}
* { box-sizing: border-box; min-width: 0; }
body { margin: 0; min-height: 100vh; display: flex; flex-direction: column; color: var(--ink); background: var(--ground); font: 18px/1.45 "Iowan Old Style", Palatino, Georgia, serif; }
h1, p { margin: 0; }
a { color: inherit; }
:focus-visible { outline: 3px solid var(--ink); outline-offset: 3px; }
.top { width: 100%; max-width: 1180px; margin: 0 auto; padding: 14px 24px; }
.brand { display: inline-block; padding: 10px 10px 10px 0; font: 700 24px/1.3 var(--poster); text-decoration: none; }
.scene { flex: 1; display: grid; grid-template-columns: 1fr 1fr; min-height: 600px; }
.head { align-self: center; display: grid; gap: 24px; justify-items: start; padding: 44px 56px 44px max(24px, calc(100% - 566px)); }
h1 { font: 800 clamp(33px, 4vw, 52px)/1.14 var(--poster); text-wrap: balance; }
p { max-width: 27em; font-size: 19px; }
.cta { min-width: 262px; min-height: 56px; padding: 10px 24px; display: inline-flex; align-items: center; justify-content: center; font: 700 19px var(--poster); color: var(--navy); background: var(--mustard); border: 2px solid var(--edge); border-radius: 2px; text-decoration: none; }
.cta:hover { background: #eebb58; }
.second { min-height: 44px; display: inline-flex; align-items: center; }
.picture { position: relative; overflow: hidden; }
svg { position: absolute; width: 100%; height: 100%; }
@media (max-width: 860px) {
  .brand { font-size: 20px; line-height: 1.5; }
  .scene { display: flex; flex-direction: column; min-height: 0; }
  .head { align-self: stretch; padding: 24px; }
  .cta { width: 100%; }
  .picture { flex: 1; min-height: 66vw; }
}
</style>
</head>
<body>
<header class="top"><a class="brand" href="/">On the Fly</a></header>
<main class="scene">
  <div class="head">
    <h1>The game is not answering</h1>
    <p>Our server cannot be reached right now. Please try again in a minute. The ranks you have earned are kept in your browser, so they are safe.</p>
    <a class="cta" href="">Try again</a>
    <a class="second" href="/">Go to the home page</a>
  </div>
  <div class="picture">
    <svg viewBox="0 0 800 800" preserveAspectRatio="xMidYMid slice" role="img" aria-label="An empty railway platform. One red suitcase stands under the lamp, and no train is coming.">
      <path fill="var(--sky1)" d="M-400-400h1600v620H-400z"/>
      <path fill="var(--sky2)" d="M-400 200h1600v90H-400z"/>
      <path fill="var(--sky3)" d="M-400 290h1600v80H-400z"/>
      <path fill="var(--sky4)" d="M-400 370h1600v130H-400z"/>
      <path fill="var(--cloud)" d="M-400 178l330-14 420 10 90 26H-400zM560 268l240-16h400v26H690z"/>
      <path fill="var(--cloud2)" d="M60 306l170-10 190 10-150 8z"/>
      <circle class="sun" cx="270" cy="376" r="66" fill="#efb52f"/>
      <path class="lit" fill="#f6ead0" d="M250 96a58 58 0 1 0 40 84a48 48 0 1 1-40-84z"/>
      <path fill="var(--far)" d="M-400 440l200-46 170 34 150-24 200 38 190-58 170 40 180-32 340 44v130H-400z"/>
      <path fill="var(--near)" d="M-400 474l260-16 240 12 260-16 300 18 540-20v110H-400z"/>
      <path fill="none" stroke="var(--post)" stroke-width="4" d="M88 400v110M66 412h44M648 400v110M626 412h44M-400 398q230 34 466 14q290 34 560 0q270 34 574 0"/>
      <path fill="var(--track)" d="M-400 500h1600v66H-400z"/>
      <path fill="none" stroke="var(--rail)" stroke-width="5" d="M-400 517h1600M-400 540h1600"/>
      <path fill="var(--floor)" d="M-400 560h1600v700H-400z"/>
      <path fill="var(--rim)" d="M-400 560h1600v14H-400z"/>
      <path fill="none" stroke="var(--joint)" stroke-width="3" d="M-400 612h1600M-400 676h1600M-400 764h1600M160 574L-90 900M290 574l-110 326M420 574l30 326M550 574l170 326M680 574l310 326"/>
      <path class="lit" fill="#f3cf86" d="M524 624a190 40 0 1 0 1 0z"/>
      <path class="sun" fill="#14203a" d="M536 664h82l330 236H790zM418 668h12l340 232h-28z"/>
      <path class="lit" fill="#14203a" d="M536 664h82l44 24h-78z"/>
      <path fill="var(--post)" d="M418 226h12v434h-12zM406 656h36v14h-36zM424 226h94v10h-94zM430 266l40-32h12l-52 44z"/>
      <path fill="var(--post)" d="M500 236h30l22 30h-74z"/>
      <path class="lit" fill="#f3cf86" d="M482 266h66l-12 14h-42z"/>
      <path fill="none" stroke="#14203a" stroke-width="8" d="M562 590v-16h30v16"/>
      <path fill="#a13a2b" d="M534 588h86v78h-86z"/>
      <path fill="#7f2b20" d="M604 588h16v78h-16z"/>
      <path fill="#e0a432" d="M548 588h9v78h-9zM588 588h9v78h-9z"/>
    </svg>
  </div>
</main>
</body>
</html>
`;
