#!/usr/bin/env python3
"""geany — editor kode lokal yang ultra ringan.

Satu file, tanpa dependency (stdlib Python saja). Menyajikan UI editor di
browser, dengan API baca/tulis file sungguhan. Proses otomatis berhenti saat
tidak dipakai (idle), jadi tidak ada daemon yang menggantung.
"""
import argparse
import json
import os
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAX_BYTES = 8 * 1024 * 1024  # 8 MB

PAGE = r'''<!doctype html>
<html lang="id" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>geany</title>
<style>
*{box-sizing:border-box}
:root{
  --font-ui: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-mono: ui-monospace, "JetBrains Mono", "SFMono-Regular", "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  --dur: .14s;
  --bg:#0c0e11; --panel:#111419; --panel2:#171b21; --border:#20252d; --border2:#2a3038;
  --fg:#e3e7ee; --muted:#828b9b; --faint:#565f6f;
  --accent:#e0b15c; --accent-dim:rgba(224,177,92,.14); --accent-fg:#1a1408;
  --sel:rgba(224,177,92,.20);
  --t-com:#5b6577; --t-key:#c79cf0; --t-str:#a6d08a; --t-num:#e6a56b; --t-fn:#7ec2ea;
  --t-tag:#e88a70; --t-attr:#e6c07b; --t-op:#8b97ab; --t-punct:#6b7486; --t-prop:#7ec2ea;
  color-scheme: dark;
}
html,body{height:100%;margin:0}
body{font-family:var(--font-ui);background:var(--bg);color:var(--fg);overflow:hidden;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;font-size:14px}
.app{display:flex;flex-direction:column;height:100vh;height:100dvh}

.topbar{display:flex;align-items:center;gap:6px;height:46px;padding:0 10px;
  border-bottom:1px solid var(--border);background:var(--panel);flex:0 0 auto}
.brand{display:flex;align-items:center;gap:9px;font-weight:600;letter-spacing:.01em;
  font-size:13.5px;color:var(--fg);padding:0 8px 0 4px;user-select:none}
.brand .dot{width:8px;height:8px;border-radius:2px;background:var(--accent);
  box-shadow:0 0 0 3px var(--accent-dim)}
.tb-actions{display:flex;align-items:center;gap:2px}
.spacer{flex:1}
.btn{display:inline-flex;align-items:center;gap:7px;height:31px;padding:0 11px;border-radius:8px;
  border:1px solid transparent;background:transparent;color:var(--muted);font:inherit;
  font-size:12.5px;cursor:pointer;transition:background var(--dur) ease,color var(--dur) ease,border-color var(--dur) ease}
.btn:hover{background:var(--panel2);color:var(--fg)}
.btn:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
.btn:active{transform:translateY(.5px)}
.btn svg{width:15px;height:15px;flex:0 0 auto}
.btn.icon{width:33px;padding:0;justify-content:center}
.btn-solid{background:var(--accent);color:var(--accent-fg);border-color:transparent;font-weight:600}
.btn-solid:hover{background:var(--accent);color:var(--accent-fg);filter:brightness(1.06)}
.btn-solid:focus-visible{outline-color:var(--fg)}

.main{flex:1;display:flex;flex-direction:column;min-width:0;min-height:0;position:relative;background:var(--bg)}
.tabs{display:flex;align-items:stretch;height:39px;flex:0 0 auto;background:var(--panel);
  border-bottom:1px solid var(--border);overflow-x:auto;overflow-y:hidden;scrollbar-width:none}
.tabs::-webkit-scrollbar{display:none}
.tab{display:flex;align-items:center;gap:8px;padding:0 9px 0 14px;font-size:12.5px;color:var(--muted);
  border-right:1px solid var(--border);position:relative;cursor:pointer;white-space:nowrap;
  max-width:240px;flex:0 0 auto;transition:color var(--dur),background var(--dur);user-select:none}
.tab:hover{color:var(--fg);background:var(--panel2)}
.tab.active{color:var(--fg);background:var(--bg)}
.tab.active::after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:2px;background:var(--accent)}
.tab .name{overflow:hidden;text-overflow:ellipsis}
.tab .dirty{width:7px;height:7px;border-radius:50%;background:var(--accent);flex:0 0 auto}
.tab .close{display:flex;width:19px;height:19px;align-items:center;justify-content:center;
  border-radius:4px;color:var(--faint);opacity:0;flex:0 0 auto;border:0;background:transparent;cursor:pointer;padding:0}
.tab:hover .close,.tab.active .close{opacity:1}
.tab .close:hover{background:var(--panel2);color:var(--fg)}
.tab .close svg{width:13px;height:13px}

.editor-wrap{flex:1;display:flex;min-height:0;overflow:hidden}
.gutter{flex:0 0 auto;padding:16px 12px 16px 16px;font-family:var(--font-mono);font-size:13px;
  line-height:1.65;color:var(--faint);white-space:pre;text-align:right;overflow:hidden;
  user-select:none;background:var(--bg);border-right:1px solid var(--border)}
.code{position:relative;flex:1;min-width:0}
.code pre,.code textarea{position:absolute;inset:0;margin:0;padding:16px 20px;
  font-family:var(--font-mono);font-size:13px;line-height:1.65;white-space:pre;tab-size:2;
  -moz-tab-size:2;overflow:auto;border:0;background:transparent}
.code pre{pointer-events:none;z-index:1;color:var(--fg);scrollbar-width:none}
.code pre::-webkit-scrollbar{display:none}
.code textarea{z-index:2;color:transparent;-webkit-text-fill-color:transparent;
  caret-color:var(--accent);resize:none;outline:none}
.code textarea::selection{background:var(--sel)}
.code textarea::-webkit-scrollbar{width:11px;height:11px}
.code textarea::-webkit-scrollbar-thumb{background:var(--border2);border-radius:8px;border:3px solid var(--bg)}
.code textarea::-webkit-scrollbar-thumb:hover{background:var(--faint)}

.empty{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;
  justify-content:center;text-align:center;background:var(--bg);z-index:5;padding:24px}
.empty.hidden{display:none}
.empty .wm{font-size:42px;font-weight:650;letter-spacing:-.03em;color:var(--fg);
  display:flex;align-items:center;gap:14px;user-select:none}
.empty .wm .dot{width:15px;height:15px;border-radius:5px;background:var(--accent);
  box-shadow:0 0 0 6px var(--accent-dim)}
.empty p{color:var(--muted);font-size:13.5px;margin:18px 0 6px;line-height:1.65;max-width:420px}
.empty .rootline{color:var(--faint);font-size:11.5px;font-family:var(--font-mono);
  max-width:80%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-bottom:24px}
.empty-actions{display:flex;gap:9px;flex-wrap:wrap;justify-content:center}
kbd{font-family:var(--font-mono);font-size:11px;padding:1px 6px;border-radius:5px;
  border:1px solid var(--border2);background:var(--panel2);color:var(--muted)}

.statusbar{flex:0 0 auto;height:29px;display:flex;align-items:center;justify-content:space-between;
  padding:0 14px;border-top:1px solid var(--border);background:var(--panel);
  font-size:11.5px;color:var(--muted);gap:12px}
.sb-left{display:flex;align-items:center;gap:8px;min-width:0;overflow:hidden}
.sb-left .fname{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--fg)}
.sb-left .fdir{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--faint)}
.sb-dirty{color:var(--accent)}
.sb-right{display:flex;align-items:center;gap:16px;flex:0 0 auto}
.sb-item{white-space:nowrap}
#lang{color:var(--accent);letter-spacing:.08em;text-transform:uppercase;font-size:10px;font-weight:600}

#toast{position:fixed;left:50%;bottom:52px;transform:translate(-50%,10px);
  background:var(--panel2);color:var(--fg);border:1px solid var(--border2);
  padding:9px 16px;border-radius:10px;font-size:12.5px;
  box-shadow:0 14px 34px rgba(0,0,0,.4);opacity:0;pointer-events:none;
  transition:opacity .18s ease,transform .18s ease;z-index:200;white-space:nowrap;max-width:80vw;
  overflow:hidden;text-overflow:ellipsis}
#toast.show{opacity:1;transform:translate(-50%,0)}
#toast.err{border-color:rgba(224,120,110,.5);color:#f1b5ae}

.overlay{position:fixed;inset:0;background:rgba(0,0,0,.5);backdrop-filter:blur(3px);
  -webkit-backdrop-filter:blur(3px);display:flex;align-items:flex-start;justify-content:center;
  padding:11vh 16px 16px;z-index:100}
.overlay.hidden{display:none}
.panel{width:min(640px,94vw);background:var(--panel);border:1px solid var(--border2);
  border-radius:14px;box-shadow:0 30px 80px rgba(0,0,0,.55);overflow:hidden;
  display:flex;flex-direction:column;max-height:72vh}
.panel.small{width:min(520px,94vw);max-height:none}
.crumbs{display:flex;align-items:center;flex-wrap:wrap;gap:1px;padding:12px 15px 10px;
  border-bottom:1px solid var(--border)}
.crumb{background:transparent;border:0;color:var(--muted);font:inherit;font-size:12px;
  cursor:pointer;padding:2px 6px;border-radius:5px}
.crumb:hover{background:var(--panel2);color:var(--fg)}
.crumb.here{color:var(--fg)}
.crumb-sep{color:var(--faint);font-size:10px;padding:0 1px}
.psearch{padding:12px 15px 6px}
.panel-input{width:100%;height:40px;background:var(--bg);border:1px solid var(--border2);
  border-radius:9px;color:var(--fg);padding:0 12px;font-size:13px;font-family:var(--font-mono);
  outline:none;transition:border-color var(--dur),box-shadow var(--dur)}
.panel-input::placeholder{color:var(--faint)}
.panel-input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-dim)}
.mlist{overflow:auto;padding:4px 8px 10px;flex:1;min-height:0}
.mrow{display:flex;align-items:center;gap:10px;width:100%;text-align:left;background:transparent;
  border:0;color:var(--muted);padding:9px 11px;border-radius:8px;cursor:pointer;
  font:inherit;font-size:13px;transition:background var(--dur),color var(--dur)}
.mrow .mname{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mrow .mmeta{color:var(--faint);font-size:10.5px;flex:0 0 auto}
.mrow .mic{color:var(--faint);display:flex;flex:0 0 auto}
.mrow .mic svg{width:15px;height:15px}
.mrow:hover{background:var(--panel2);color:var(--fg)}
.mrow.sel{background:var(--accent-dim);color:var(--fg)}
.mrow.sel .mic{color:var(--accent)}
.m-empty{color:var(--faint);font-size:12.5px;padding:22px;text-align:center}
.panel-foot{padding:9px 15px;border-top:1px solid var(--border);color:var(--faint);
  font-size:11px;display:flex;gap:16px;flex-wrap:wrap}
.save-body{padding:16px 16px 0}
.save-body label{display:block;font-size:11px;color:var(--muted);margin-bottom:8px;
  letter-spacing:.04em;text-transform:uppercase}
.save-actions{display:flex;justify-content:flex-end;gap:8px;padding:16px}

.tok-com{color:var(--t-com);font-style:italic}
.tok-key{color:var(--t-key)}
.tok-str{color:var(--t-str)}
.tok-num{color:var(--t-num)}
.tok-fn{color:var(--t-fn)}
.tok-tag{color:var(--t-tag)}
.tok-attr{color:var(--t-attr)}
.tok-op{color:var(--t-op)}
.tok-punct{color:var(--t-punct)}
.tok-prop{color:var(--t-prop)}

@media (max-width:720px){
  .brand{font-size:12.5px}
  .topbar{gap:2px;padding:0 6px}
  .btn{padding:0 8px}
  .sb-right{gap:11px}
  .sb-item.hide-sm{display:none}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand"><span class="dot"></span>geany</div>
    <div class="tb-actions">
      <button class="btn" id="btnNew" title="File baru (Ctrl+N)">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M17 21H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7l5 5v11a2 2 0 0 1-2 2z"/><path d="M12 11v6M9 14h6"/></svg>
        <span class="hide-sm">Baru</span>
      </button>
      <button class="btn" id="btnOpen" title="Buka file (Ctrl+O)">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>
        <span class="hide-sm">Buka</span>
      </button>
      <button class="btn" id="btnSave" title="Simpan (Ctrl+S)">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><path d="M17 21v-8H7v8"/><path d="M7 3v5h8"/></svg>
        <span class="hide-sm">Simpan</span>
      </button>
    </div>
    <div class="spacer"></div>
    <div class="tb-actions">
      <button class="btn icon" id="btnHelp" title="Shortcut">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.1"/><path d="M12 17h.01"/></svg>
      </button>
    </div>
  </header>

  <main class="main">
    <div class="tabs" id="tabs" role="tablist"></div>
    <div class="editor-wrap" id="editorWrap" style="display:none">
      <div class="gutter" id="gutter">1</div>
      <div class="code">
        <pre id="hl"><code></code></pre>
        <textarea id="ta" spellcheck="false" autocapitalize="off" autocomplete="off"
          autocorrect="off" wrap="off" aria-label="Editor kode"></textarea>
      </div>
    </div>
    <div class="empty" id="empty">
      <div class="wm"><span class="dot"></span>geany</div>
      <p>Editor ringan yang langsung menulis ke disk. Buka file dengan <kbd>Ctrl</kbd>+<kbd>O</kbd>, atau mulai dari kosong.</p>
      <div class="rootline" id="rootline"></div>
      <div class="empty-actions">
        <button class="btn btn-solid" id="emptyOpen">Buka file</button>
        <button class="btn" id="emptyNew">File baru</button>
      </div>
    </div>
  </main>

  <footer class="statusbar">
    <div class="sb-left" id="sbLeft"><span class="fname" id="statusFile">Belum ada file</span></div>
    <div class="sb-right">
      <span class="sb-item" id="lang"></span>
      <span class="sb-item hide-sm" id="chars"></span>
      <span class="sb-item" id="pos"></span>
    </div>
  </footer>
</div>

<div class="overlay hidden" id="openOverlay">
  <div class="panel" role="dialog" aria-label="Buka file">
    <div class="crumbs" id="crumbs"></div>
    <div class="psearch">
      <input id="filter" class="panel-input" placeholder="Cari file, atau ketik path lalu Enter…"
        autocomplete="off" spellcheck="false" aria-label="Cari file">
    </div>
    <div class="mlist" id="mlist"></div>
    <div class="panel-foot"><span>↑ ↓ pilih</span><span>↵ buka</span><span>esc tutup</span></div>
  </div>
</div>

<div class="overlay hidden" id="saveOverlay">
  <div class="panel small" role="dialog" aria-label="Simpan file">
    <form id="saveForm">
      <div class="save-body">
        <label for="savePath">Simpan sebagai &middot; path relatif terhadap root</label>
        <input id="savePath" class="panel-input" autocomplete="off" spellcheck="false">
      </div>
      <div class="save-actions">
        <button type="button" class="btn" id="saveCancel">Batal</button>
        <button type="submit" class="btn btn-solid">Simpan</button>
      </div>
    </form>
  </div>
</div>

<div class="overlay hidden" id="helpOverlay">
  <div class="panel small" role="dialog" aria-label="Shortcut">
    <div class="save-body"><label>Shortcut</label></div>
    <div class="mlist" style="padding:6px 16px 14px">
      <div class="mrow" style="cursor:default"><span class="mname">Buka file</span><span class="mmeta">Ctrl O</span></div>
      <div class="mrow" style="cursor:default"><span class="mname">Simpan</span><span class="mmeta">Ctrl S</span></div>
      <div class="mrow" style="cursor:default"><span class="mname">Simpan sebagai</span><span class="mmeta">Ctrl Shift S</span></div>
      <div class="mrow" style="cursor:default"><span class="mname">File baru</span><span class="mmeta">Ctrl N</span></div>
      <div class="mrow" style="cursor:default"><span class="mname">Tutup tab</span><span class="mmeta">Ctrl W</span></div>
      <div class="mrow" style="cursor:default"><span class="mname">Indent 2 spasi</span><span class="mmeta">Tab</span></div>
    </div>
  </div>
</div>

<div id="toast" role="status" aria-live="polite"></div>

<script>
(function(){
  "use strict";
  var $ = function(s){ return document.querySelector(s); };

  var ta = $("#ta"), hlPre = $("#hl"), hl = $("#hl").firstElementChild, gutter = $("#gutter"),
      tabsEl = $("#tabs"), emptyEl = $("#empty"), editorWrap = $("#editorWrap"),
      statusFile = $("#statusFile"), sbLeft = $("#sbLeft"), posEl = $("#pos"), charsEl = $("#chars"),
      langEl = $("#lang"), toastEl = $("#toast"), rootline = $("#rootline"),
      openOverlay = $("#openOverlay"), filterEl = $("#filter"), crumbsEl = $("#crumbs"),
      listEl = $("#mlist"), saveOverlay = $("#saveOverlay"), saveInput = $("#savePath"),
      saveForm = $("#saveForm"), helpOverlay = $("#helpOverlay");

  var S = { tabs: [], active: -1, rootName: "root", root: "", browse: "",
            entries: [], items: [], sel: 0, seq: 0, gutterN: -1, filter: "" };

  var ICON = {
    file: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M17 21H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h7l5 5v11a2 2 0 0 1-2 2z"/></svg>',
    dir: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
    close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>'
  };

  /* ---------- helpers ---------- */
  var esc = function(s){ return s.replace(/[&<>]/g, function(c){ return c === "&" ? "&amp;" : c === "<" ? "&lt;" : "&gt;"; }); };
  var sp = function(c, t){ return '<span class="tok-' + c + '">' + t + "</span>"; };
  function basename(p){ var a = String(p).split("/"); return a[a.length - 1]; }
  function dirname(p){ var a = String(p).split("/"); a.pop(); return a.join("/"); }

  var toastT = 0;
  function toast(msg, isErr){
    toastEl.textContent = msg;
    toastEl.classList.toggle("err", !!isErr);
    toastEl.classList.add("show");
    clearTimeout(toastT);
    toastT = setTimeout(function(){ toastEl.classList.remove("show"); }, 1900);
  }

  function api(path, opts){
    return fetch(path, opts).then(function(res){
      var ct = res.headers.get("content-type") || "";
      return (ct.indexOf("json") >= 0 ? res.json() : res.text()).then(function(data){
        if(!res.ok) throw new Error((data && data.error) || res.statusText);
        return data;
      });
    });
  }

  /* ---------- language + highlight ---------- */
  var LANG_BY_EXT = {
    html:"html", htm:"html", xhtml:"html", xml:"html", svg:"html", vue:"html", svelte:"html",
    css:"css", scss:"css", less:"css", sass:"css",
    md:"md", markdown:"md", mdx:"md",
    json:"json", jsonc:"json",
    py:"py", pyw:"py",
    js:"js", jsx:"js", ts:"js", tsx:"js", mjs:"js", cjs:"js",
    sh:"sh", bash:"sh", zsh:"sh", rb:"rb", php:"php", go:"go", rs:"rs",
    java:"java", c:"c", h:"c", cpp:"cpp", hpp:"cpp", cc:"cpp", cs:"cs",
    kt:"kt", swift:"swift", sql:"sql", yml:"yml", yaml:"yml", toml:"toml",
    ini:"ini", conf:"ini", env:"sh", txt:"plain"
  };
  var HASH_LANGS = { py:1, sh:1, rb:1, yml:1, toml:1, ini:1 };
  function detectLang(name){
    var i = String(name).lastIndexOf(".");
    if(i < 0) return "plain";
    var ext = String(name).slice(i + 1).toLowerCase();
    return LANG_BY_EXT[ext] || "plain";
  }

  var KW = new Set(("if else elif for while do return break continue function def class var let const new this self " +
    "typeof instanceof in of switch case default try catch except finally throw raise async await yield delete void " +
    "import export from as extends super static get set null undefined None True False true false NaN Infinity " +
    "int float double char bool boolean string public private protected enum interface implements package include " +
    "using struct fn impl trait mut pub use mod match where loop lambda pass and or not is with global nonlocal " +
    "assert print end then begin fun val type object override abstract final synchronized throws transient volatile " +
    "namespace operator readonly declare keyof infer never unknown any number symbol bigint").split(/\s+/));

  var RX_CODE = /(\/\*[\s\S]*?\*\/)|(\/\/[^\n]*)|("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`)|(0[xX][0-9a-fA-F]+|0[bB][01]+|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|([A-Za-z_$][\w$]*)|([{}()\[\];,.:?+\-*\/%<>=!&|^~]+)/g;
  var RX_HASH = /(#[^\n]*)|(\x22\x22\x22[\s\S]*?\x22\x22\x22|\x27\x27\x27[\s\S]*?\x27\x27\x27|"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')|(0[xX][0-9a-fA-F]+|0[bB][01]+|\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|([A-Za-z_$][\w$]*)|([{}()\[\];,.:?+\-*\/%<>=!&|^~]+)/g;
  var RX_CSS = /(\/\*[\s\S]*?\*\/)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(@[\w-]+)|(#[0-9a-fA-F]{3,8}\b)|(-?(?:\d*\.\d+|\d+)(?:%|[a-zA-Z]+)?)|([A-Za-z-]+)(?=\s*:)|([{}();:,>+~*])/g;

  function hlCode(src, hash){
    var rx = hash ? RX_HASH : RX_CODE;
    rx.lastIndex = 0;
    var out = [], last = 0, m;
    while((m = rx.exec(src))){
      if(m.index > last) out.push(esc(src.slice(last, m.index)));
      var t = m[0], word, k, prev;
      if(!hash){
        if(m[1] || m[2]) out.push(sp("com", esc(t)));
        else if(m[3]) out.push(sp("str", esc(t)));
        else if(m[4]) out.push(sp("num", esc(t)));
        else if(m[5]){
          word = t;
          if(KW.has(word)) out.push(sp("key", esc(word)));
          else {
            k = m.index + t.length;
            while(k < src.length && (src[k] === " " || src[k] === "\t")) k++;
            prev = src[m.index - 1];
            if(src[k] === "(") out.push(sp("fn", esc(word)));
            else if(prev === ".") out.push(sp("prop", esc(word)));
            else out.push(esc(word));
          }
        } else if(m[6]) out.push(sp("op", esc(t)));
      } else {
        if(m[1]) out.push(sp("com", esc(t)));
        else if(m[2]) out.push(sp("str", esc(t)));
        else if(m[3]) out.push(sp("num", esc(t)));
        else if(m[4]){
          word = t;
          if(KW.has(word)) out.push(sp("key", esc(word)));
          else {
            k = m.index + t.length;
            while(k < src.length && (src[k] === " " || src[k] === "\t")) k++;
            prev = src[m.index - 1];
            if(src[k] === "(") out.push(sp("fn", esc(word)));
            else if(prev === ".") out.push(sp("prop", esc(word)));
            else out.push(esc(word));
          }
        } else if(m[5]) out.push(sp("op", esc(t)));
      }
      last = m.index + t.length;
    }
    if(last < src.length) out.push(esc(src.slice(last)));
    return out.join("");
  }

  function hlCss(src){
    RX_CSS.lastIndex = 0;
    var out = [], last = 0, m;
    while((m = RX_CSS.exec(src))){
      if(m.index > last) out.push(esc(src.slice(last, m.index)));
      var t = m[0];
      if(m[1]) out.push(sp("com", esc(t)));
      else if(m[2]) out.push(sp("str", esc(t)));
      else if(m[3]) out.push(sp("key", esc(t)));
      else if(m[4] || m[5]) out.push(sp("num", esc(t)));
      else if(m[6]) out.push(sp("prop", esc(t)));
      else out.push(sp("punct", esc(t)));
      last = m.index + t.length;
    }
    if(last < src.length) out.push(esc(src.slice(last)));
    return out.join("");
  }

  function hlHtml(src){
    var out = "", i = 0, n = src.length, ch, j, pre, m, seg, am, flush, k, q;
    flush = function(){ if(seg){ out += esc(seg); seg = ""; } };
    while(i < n){
      ch = src[i];
      if(ch === "<"){
        if(src.startsWith("<!--", i)){
          j = src.indexOf("-->", i + 4); j = j < 0 ? n : j + 3;
          out += sp("com", esc(src.slice(i, j))); i = j; continue;
        }
        if(src.startsWith("<!", i) || src.startsWith("<?", i)){
          j = src.indexOf(">", i); j = j < 0 ? n : j + 1;
          out += sp("punct", esc(src.slice(i, j))); i = j; continue;
        }
        j = i + 1; pre = "<";
        if(src[j] === "/"){ pre = "</"; j++; }
        m = /^[A-Za-z][\w:-]*/.exec(src.slice(j));
        if(m){
          out += sp("punct", esc(pre));
          out += sp("tag", esc(m[0]));
          j += m[0].length;
          seg = "";
          while(j < n && src[j] !== ">"){
            ch = src[j];
            if(ch === '"' || ch === "'"){
              flush();
              q = ch; k = j + 1;
              while(k < n && src[k] !== q){ if(src[k] === "\\") k++; k++; }
              k = Math.min(k + 1, n);
              out += sp("str", esc(src.slice(j, k))); j = k;
            } else if(ch === "/"){
              flush(); out += sp("punct", "/"); j++;
            } else {
              am = /^[A-Za-z_:@][\w:.-]*/.exec(src.slice(j));
              if(am && /\s/.test(src[j - 1] || " ")){
                flush(); out += sp("attr", esc(am[0])); j += am[0].length;
              } else { seg += ch; j++; }
            }
          }
          flush();
          if(j < n && src[j] === ">"){ out += sp("punct", "&gt;"); j++; }
          i = j; continue;
        }
        out += sp("punct", "&lt;"); i++; continue;
      }
      j = src.indexOf("<", i); if(j < 0) j = n;
      out += esc(src.slice(i, j)); i = j;
    }
    return out;
  }

  function hlMd(src){
    var inFence = false;
    return src.split("\n").map(function(line){
      if(/^\s*(```|~~~)/.test(line)){ inFence = !inFence; return sp("key", esc(line)); }
      if(inFence) return sp("str", esc(line));
      if(/^\s{0,3}#{1,6}\s/.test(line)) return sp("key", esc(line));
      if(/^\s*>\s/.test(line)) return sp("com", esc(line));
      var h = esc(line);
      h = h.replace(/(`[^`]+`)/g, '<span class="tok-str">$1</span>');
      h = h.replace(/(\*\*[^*]+\*\*)/g, '<span class="tok-key">$1</span>');
      return h;
    }).join("\n");
  }

  function highlight(src, lang){
    switch(lang){
      case "html": return hlHtml(src);
      case "css": return hlCss(src);
      case "md": return hlMd(src);
      case "plain": return esc(src);
      default: return hlCode(src, !!HASH_LANGS[lang]);
    }
  }

  /* ---------- rendering ---------- */
  function tab(){ return S.tabs[S.active] || null; }

  function renderTabs(){
    tabsEl.innerHTML = "";
    S.tabs.forEach(function(t, i){
      var el = document.createElement("div");
      el.className = "tab" + (i === S.active ? " active" : "");
      el.setAttribute("role", "tab");
      el.tabIndex = 0;
      var nm = document.createElement("span");
      nm.className = "name";
      nm.textContent = t.name;
      el.appendChild(nm);
      if(t.content !== t.saved){
        var d = document.createElement("span");
        d.className = "dirty";
        el.appendChild(d);
      }
      var cb = document.createElement("button");
      cb.className = "close";
      cb.title = "Tutup";
      cb.innerHTML = ICON.close;
      cb.addEventListener("click", function(e){ e.stopPropagation(); closeTab(i); });
      el.appendChild(cb);
      el.addEventListener("click", function(){ setActive(i); });
      el.addEventListener("keydown", function(e){
        if(e.key === "Enter" || e.key === " "){ e.preventDefault(); setActive(i); }
      });
      tabsEl.appendChild(el);
    });
  }

  function updateSyntax(){
    var t = tab();
    if(!t) return;
    hl.innerHTML = highlight(t.content, t.lang) + "\n";
  }

  function updateGutter(){
    var t = tab();
    var n = t ? t.content.split("\n").length : 1;
    if(n === S.gutterN) return;
    S.gutterN = n;
    var out = "";
    for(var i = 1; i <= n; i++) out += i + (i < n ? "\n" : "");
    gutter.textContent = out;
  }

  function updateCaret(){
    var t = tab();
    if(!t){ posEl.textContent = ""; return; }
    var v = ta.value, pos = ta.selectionStart;
    var before = v.slice(0, pos);
    var line = before.split("\n").length;
    var col = pos - before.lastIndexOf("\n");
    posEl.textContent = "Ln " + line + ", Col " + col;
  }

  function renderEditor(){
    var t = tab();
    if(!t){
      editorWrap.style.display = "none";
      emptyEl.classList.remove("hidden");
      return;
    }
    emptyEl.classList.add("hidden");
    editorWrap.style.display = "flex";
    ta.value = t.content;
    ta.scrollTop = 0; ta.scrollLeft = 0;
    hlPre.scrollTop = 0; hlPre.scrollLeft = 0;
    gutter.scrollTop = 0;
    S.gutterN = -1;
    updateSyntax();
    updateGutter();
    updateCaret();
    ta.setSelectionRange(0, 0);
    updateStatus();
    updateLang();
  }

  function updateStatus(){
    var t = tab();
    sbLeft.innerHTML = "";
    if(!t){
      var none = document.createElement("span");
      none.className = "fname";
      none.textContent = "Belum ada file";
      sbLeft.appendChild(none);
      charsEl.textContent = "";
      posEl.textContent = "";
      return;
    }
    var dirty = t.content !== t.saved;
    if(t.path && t.path.indexOf("/") >= 0){
      var d = document.createElement("span");
      d.className = "fdir";
      d.textContent = dirname(t.path) + "/";
      sbLeft.appendChild(d);
    }
    var f = document.createElement("span");
    f.className = "fname";
    f.textContent = t.name;
    sbLeft.appendChild(f);
    if(dirty){
      var dot = document.createElement("span");
      dot.className = "sb-dirty";
      dot.textContent = "●";
      sbLeft.appendChild(dot);
    }
    charsEl.textContent = t.content.length.toLocaleString() + " chr";
  }

  function updateLang(){
    var t = tab();
    langEl.textContent = t ? (t.lang === "plain" ? "TEXT" : t.lang) : "";
  }

  function updateTabsDirty(){
    var t = tab();
    if(!t) return;
    var el = tabsEl.children[S.active];
    if(!el) return;
    var dirty = t.content !== t.saved;
    var dot = el.querySelector(".dirty");
    if(dirty && !dot){
      var d = document.createElement("span");
      d.className = "dirty";
      el.insertBefore(d, el.querySelector(".close"));
    } else if(!dirty && dot){
      dot.remove();
    }
  }

  var raf = 0;
  function schedule(){
    if(raf) return;
    raf = requestAnimationFrame(function(){
      raf = 0;
      var t = tab();
      if(!t) return;
      updateSyntax();
      updateGutter();
      updateStatus();
      updateTabsDirty();
      updateCaret();
      updateLang();
    });
  }

  function renderAll(){
    renderTabs();
    renderEditor();
    updateStatus();
    updateLang();
  }

  function setActive(i){
    if(i < 0 || i >= S.tabs.length) return;
    S.active = i;
    renderAll();
    ta.focus();
  }

  function focusEditor(){
    ta.focus();
    try{ ta.setSelectionRange(0, 0); }catch(e){}
  }

  /* ---------- tab ops ---------- */
  function addTab(o){
    if(o.path){
      for(var i = 0; i < S.tabs.length; i++){
        if(S.tabs[i].path === o.path){ setActive(i); return; }
      }
    }
    var t = {
      name: o.name || "untitled",
      path: o.path || null,
      content: o.content || "",
      saved: o.content || "",
      lang: detectLang(o.name || "")
    };
    S.tabs.push(t);
    S.active = S.tabs.length - 1;
    renderAll();
    focusEditor();
  }

  function newTab(){
    S.seq++;
    addTab({ name: "untitled-" + S.seq, content: "" });
  }

  function closeTab(i){
    var t = S.tabs[i];
    if(!t) return;
    if(t.content !== t.saved && !confirm('Tutup "' + t.name + '" tanpa menyimpan?')) return;
    S.tabs.splice(i, 1);
    if(S.active > i) S.active--;
    else if(S.active === i) S.active = Math.min(i, S.tabs.length - 1);
    if(!S.tabs.length) S.active = -1;
    S.gutterN = -1;
    renderAll();
  }

  /* ---------- file IO ---------- */
  function openError(e){ toast(e && e.message ? e.message : "Terjadi kesalahan", true); }

  function openFile(path){
    api("/api/read?path=" + encodeURIComponent(path)).then(function(d){
      addTab({ path: d.path, name: basename(d.path), content: d.content });
      closeModals();
    }).catch(openError);
  }

  function writePath(p, content, t){
    return api("/api/write", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path: p, content: content })
    }).then(function(d){
      t.path = d.path;
      t.name = basename(d.path);
      t.saved = t.content;
      t.lang = detectLang(t.name);
      renderTabs();
      updateStatus();
      updateLang();
      toast("Tersimpan · " + t.name);
      return true;
    }).catch(function(e){
      toast("Gagal menyimpan: " + (e.message || e), true);
      return false;
    });
  }

  function saveActive(){
    var t = tab();
    if(!t) return;
    if(t.path) writePath(t.path, t.content, t);
    else openSaveModal();
  }

  function openSaveModal(){
    var t = tab();
    if(!t) return;
    saveOverlay.classList.remove("hidden");
    var base = S.browse ? S.browse + "/" : "";
    var suggestion = t.path ? t.path : base + (t.name === "untitled" || /^untitled-\d+$/.test(t.name) ? "untitled.txt" : t.name);
    saveInput.value = suggestion;
    setTimeout(function(){ saveInput.focus(); saveInput.setSelectionRange(suggestion.length, suggestion.length); }, 20);
  }

  /* ---------- file picker ---------- */
  function navigate(p){
    return api("/api/list?path=" + encodeURIComponent(p || "")).then(function(d){
      S.rootName = d.name || "root";
      S.root = d.root || "";
      S.browse = d.path || "";
      S.entries = d.entries || [];
      S.sel = 0;
      renderCrumbs();
      renderList();
      rootline.textContent = S.root;
    });
  }

  function renderCrumbs(){
    crumbsEl.innerHTML = "";
    var rootB = document.createElement("button");
    rootB.className = "crumb" + (S.browse ? "" : " here");
    rootB.textContent = S.rootName;
    rootB.addEventListener("click", function(){ navigate(""); });
    crumbsEl.appendChild(rootB);
    if(!S.browse) return;
    var segs = S.browse.split("/"), acc = "";
    segs.forEach(function(seg, idx){
      acc = acc ? acc + "/" + seg : seg;
      var sep = document.createElement("span");
      sep.className = "crumb-sep";
      sep.textContent = "/";
      crumbsEl.appendChild(sep);
      (function(target, last){
        var b = document.createElement("button");
        b.className = "crumb" + (last ? " here" : "");
        b.textContent = seg;
        b.addEventListener("click", function(){ navigate(target); });
        crumbsEl.appendChild(b);
      })(acc, idx === segs.length - 1);
    });
  }

  function fmtSize(n){
    if(n == null) return "";
    if(n < 1024) return n + " B";
    if(n < 1024 * 1024) return (n / 1024).toFixed(n < 10240 ? 1 : 0) + " KB";
    return (n / 1024 / 1024).toFixed(1) + " MB";
  }

  function renderList(){
    var q = S.filter.toLowerCase();
    var items = S.entries.filter(function(e){
      if(!q) return true;
      return e.name.toLowerCase().indexOf(q) >= 0 || e.path.toLowerCase().indexOf(q) >= 0;
    });
    S.items = items;
    if(S.sel >= items.length) S.sel = Math.max(0, items.length - 1);
    listEl.innerHTML = "";
    if(!items.length){
      listEl.innerHTML = '<div class="m-empty">Tidak ada hasil di folder ini</div>';
      return;
    }
    items.forEach(function(e, i){
      var row = document.createElement("button");
      row.type = "button";
      row.className = "mrow" + (i === S.sel ? " sel" : "");
      row.innerHTML = '<span class="mic">' + (e.dir ? ICON.dir : ICON.file) + '</span>' +
        '<span class="mname"></span><span class="mmeta"></span>';
      row.querySelector(".mname").textContent = e.name;
      row.querySelector(".mmeta").textContent = e.dir ? "folder" : fmtSize(e.size);
      row.addEventListener("click", function(){ activate(e); });
      row.addEventListener("mouseenter", function(){ S.sel = i; paintSel(); });
      listEl.appendChild(row);
    });
  }

  function paintSel(){
    var rows = listEl.querySelectorAll(".mrow");
    for(var i = 0; i < rows.length; i++) rows[i].classList.toggle("sel", i === S.sel);
    var cur = rows[S.sel];
    if(cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
  }

  function activate(e){
    if(e.dir) navigate(e.path);
    else openFile(e.path);
  }

  function openModal(){
    openOverlay.classList.remove("hidden");
    filterEl.value = "";
    S.filter = "";
    S.sel = 0;
    navigate(S.browse || "").then(function(){ setTimeout(function(){ filterEl.focus(); }, 20); });
  }

  function closeModals(){
    openOverlay.classList.add("hidden");
    saveOverlay.classList.add("hidden");
    helpOverlay.classList.add("hidden");
  }

  /* ---------- events ---------- */
  $("#btnNew").addEventListener("click", newTab);
  $("#emptyNew").addEventListener("click", newTab);
  $("#btnOpen").addEventListener("click", openModal);
  $("#emptyOpen").addEventListener("click", openModal);
  $("#btnSave").addEventListener("click", saveActive);
  $("#btnHelp").addEventListener("click", function(){ helpOverlay.classList.remove("hidden"); });
  $("#saveCancel").addEventListener("click", closeModals);

  openOverlay.addEventListener("mousedown", function(e){ if(e.target === openOverlay) closeModals(); });
  saveOverlay.addEventListener("mousedown", function(e){ if(e.target === saveOverlay) closeModals(); });
  helpOverlay.addEventListener("mousedown", function(e){ if(e.target === helpOverlay || e.target === helpOverlay.querySelector(".panel")){ if(e.target === helpOverlay) closeModals(); } });
  helpOverlay.addEventListener("click", function(e){ var p = e.target.closest(".panel"); if(!p) closeModals(); });

  filterEl.addEventListener("input", function(){ S.filter = filterEl.value; S.sel = 0; renderList(); });
  filterEl.addEventListener("keydown", function(e){
    if(e.key === "ArrowDown"){ e.preventDefault(); S.sel = Math.min(S.items.length - 1, S.sel + 1); paintSel(); }
    else if(e.key === "ArrowUp"){ e.preventDefault(); S.sel = Math.max(0, S.sel - 1); paintSel(); }
    else if(e.key === "Enter"){
      e.preventDefault();
      var v = filterEl.value.trim();
      if(v.indexOf("/") >= 0){ openFile(v); return; }
      var it = S.items[S.sel];
      if(it) activate(it);
    } else if(e.key === "Escape"){ closeModals(); }
  });

  saveForm.addEventListener("submit", function(e){
    e.preventDefault();
    var t = tab();
    if(!t) return;
    var p = saveInput.value.trim().replace(/^\/+/, "");
    if(!p){ toast("Path tidak boleh kosong", true); return; }
    writePath(p, t.content, t).then(function(ok){ if(ok) closeModals(); });
  });

  ta.addEventListener("input", function(){
    var t = tab();
    if(!t) return;
    t.content = ta.value;
    schedule();
  });

  ta.addEventListener("scroll", function(){
    hlPre.scrollTop = ta.scrollTop;
    hlPre.scrollLeft = ta.scrollLeft;
    gutter.scrollTop = ta.scrollTop;
  });

  ["click", "keyup", "select"].forEach(function(ev){
    ta.addEventListener(ev, updateCaret);
  });
  document.addEventListener("selectionchange", function(){
    if(document.activeElement === ta) updateCaret();
  });

  ta.addEventListener("keydown", function(e){
    if(e.key === "Tab"){
      e.preventDefault();
      var s = ta.selectionStart, en = ta.selectionEnd, v = ta.value;
      if(s !== en){
        var lineStart = v.lastIndexOf("\n", s - 1) + 1;
        var block = v.slice(lineStart, en);
        var indented = block.replace(/^/gm, "  ");
        ta.setRangeText(indented, lineStart, en, "select");
      } else {
        ta.setRangeText("  ", s, en, "end");
      }
      ta.dispatchEvent(new Event("input"));
    }
  });

  document.addEventListener("keydown", function(e){
    var mod = e.ctrlKey || e.metaKey;
    if(!mod){
      return;
    }
    var k = e.key.toLowerCase();
    if(k === "s"){ e.preventDefault(); if(e.shiftKey) openSaveModal(); else saveActive(); }
    else if(k === "o"){ e.preventDefault(); openModal(); }
    else if(k === "n"){ e.preventDefault(); newTab(); }
    else if(k === "w"){ e.preventDefault(); if(S.active >= 0) closeTab(S.active); }
    else if(k === "p"){ e.preventDefault(); openModal(); }
  });

  document.addEventListener("keydown", function(e){
    if(e.key === "Escape") closeModals();
  });

  window.addEventListener("beforeunload", function(e){
    var dirty = S.tabs.some(function(t){ return t.content !== t.saved; });
    if(dirty){ e.preventDefault(); e.returnValue = ""; }
  });

  /* ---------- keep-alive (auto-shutdown saat idle) ---------- */
  fetch("/api/ping").catch(function(){});
  setInterval(function(){ fetch("/api/ping").catch(function(){}); }, 10000);

  /* ---------- boot ---------- */
  navigate("").then(function(){
    var bootFile = new URLSearchParams(location.search).get("open");
    if(bootFile) openFile(bootFile);
  }).catch(function(){
    rootline.textContent = "Server tidak merespons";
  });
})();
</script>
</body>
</html>
'''


class State:
    root: Path = Path.cwd()
    idle: int = 600
    last_ping: float = time.time()
    pinged: bool = False


STATE = State()


class Handler(BaseHTTPRequestHandler):
    server_version = "geany/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    # -- helpers -----------------------------------------------------------
    def _touch(self):
        STATE.last_ping = time.time()
        STATE.pinged = True

    def _send(self, code, body, ctype):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False), "application/json; charset=utf-8")

    def _err(self, code, msg):
        self._json({"error": msg}, code)

    def _safe(self, rel):
        rel = (rel or "").strip().replace("\\", "/")
        while rel.startswith("/"):
            rel = rel[1:]
        root = STATE.root
        p = (root / rel).resolve()
        if p != root and root not in p.parents:
            raise ValueError("Path di luar root")
        return p

    # -- GET ---------------------------------------------------------------
    def do_GET(self):
        self._touch()
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        path = u.path

        try:
            if path in ("/", "/index.html"):
                self._send(200, PAGE, "text/html; charset=utf-8")
                return
            if path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
                return
            if path == "/api/ping":
                self._json({"ok": True})
                return
            if path == "/api/list":
                rel = q.get("path", [""])[0]
                self._api_list(rel)
                return
            if path == "/api/read":
                rel = q.get("path", [""])[0]
                self._api_read(rel)
                return
            self._err(404, "Tidak ditemukan")
        except ValueError as e:
            self._err(400, str(e))
        except FileNotFoundError:
            self._err(404, "File tidak ditemukan")
        except Exception as e:  # pragma: no cover - defensive
            self._err(500, str(e))

    def _api_list(self, rel):
        p = self._safe(rel)
        if not p.exists():
            raise FileNotFoundError(rel)
        if not p.is_dir():
            raise ValueError("Bukan folder")
        entries = []
        try:
            children = sorted(p.iterdir(), key=lambda c: (not c.is_dir(), c.name.lower()))
        except PermissionError:
            children = []
        for c in children:
            if c.name.startswith("."):
                continue
            try:
                is_dir = c.is_dir()
                size = None if is_dir else c.stat().st_size
            except OSError:
                continue
            relp = c.relative_to(STATE.root).as_posix()
            entries.append({
                "name": c.name,
                "path": relp,
                "dir": is_dir,
                "size": size,
            })
        parent = ""
        if p != STATE.root:
            parent = p.parent.relative_to(STATE.root).as_posix()
        self._json({
            "root": str(STATE.root),
            "name": STATE.root.name or str(STATE.root),
            "path": "" if p == STATE.root else p.relative_to(STATE.root).as_posix(),
            "parent": parent,
            "entries": entries,
        })

    def _api_read(self, rel):
        p = self._safe(rel)
        if not p.exists():
            raise FileNotFoundError(rel)
        if p.is_dir():
            raise ValueError("Itu sebuah folder")
        size = p.stat().st_size
        if size > MAX_BYTES:
            raise ValueError("File terlalu besar (maks 8 MB)")
        data = p.read_bytes()
        if b"\x00" in data:
            raise ValueError("File biner, tidak bisa dibuka")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("Bukan teks UTF-8")
        if text.startswith("\ufeff"):
            text = text[1:]
        self._json({
            "path": p.relative_to(STATE.root).as_posix(),
            "content": text,
            "size": size,
        })

    # -- POST --------------------------------------------------------------
    def do_POST(self):
        self._touch()
        u = urllib.parse.urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(n) if n else b"{}"
            data = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            self._err(400, "Body tidak valid")
            return

        try:
            if u.path == "/api/write":
                self._api_write(data)
                return
            self._err(404, "Tidak ditemukan")
        except ValueError as e:
            self._err(400, str(e))
        except Exception as e:  # pragma: no cover
            self._err(500, str(e))

    def _api_write(self, data):
        rel = str(data.get("path", "")).strip()
        content = data.get("content", "")
        if not rel:
            raise ValueError("Path kosong")
        if not isinstance(content, str):
            raise ValueError("Konten tidak valid")
        p = self._safe(rel)
        if p.exists() and p.is_dir():
            raise ValueError("Target adalah folder")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        self._json({
            "ok": True,
            "path": p.relative_to(STATE.root).as_posix(),
            "size": p.stat().st_size,
        })


def watchdog():
    while True:
        time.sleep(5)
        if STATE.pinged and (time.time() - STATE.last_ping) > STATE.idle:
            os._exit(0)


def main():
    ap = argparse.ArgumentParser(description="geany — editor lokal ultra ringan")
    ap.add_argument("--root", default=os.getcwd(), help="folder yang boleh diedit")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--idle", type=int, default=600,
                    help="detik tanpa aktivitas sebelum berhenti (0 = nonaktif)")
    ap.add_argument("--open-file", default="",
                    help="file (relatif terhadap root) yang dibuka otomatis")
    ap.add_argument("--no-open", action="store_true", help="jangan buka browser")
    args = ap.parse_args()

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        root = Path.home().resolve()
    STATE.root = root
    STATE.idle = args.idle
    STATE.last_ping = time.time()

    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    port = httpd.server_address[1]
    url = "http://{}:{}/".format(args.host, port)
    if args.open_file:
        url += "?open=" + urllib.parse.quote(args.open_file)

    if args.idle > 0:
        threading.Thread(target=watchdog, daemon=True).start()
    if not args.no_open:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    print("geany · {}  root={}".format(url, root), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
