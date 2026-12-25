// Copies the web app into www/ for the native (Capacitor) builds.
// The app has no build step; this only picks the files the app needs,
// the same set the Pages workflow stages, minus the service worker.
import { cpSync, rmSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';

const out = 'www';
rmSync(out, { recursive: true, force: true });
mkdirSync(out);
for (const f of ['index.html', 'app.css', 'manifest.webmanifest', 'README.md', 'js', 'icons']) cpSync(f, `${out}/${f}`, { recursive: true });
cpSync('docs/img', `${out}/docs/img`, { recursive: true });

// Same build stamp as the Pages deploy, so Settings shows which build is installed.
const sha = (process.env.GITHUB_SHA || 'local').slice(0, 7);
const when = new Date().toISOString().slice(5, 16).replace('T', ' ') + 'Z';
const app = `${out}/js/app.js`;
writeFileSync(app, readFileSync(app, 'utf8').replace('__BUILD__', `${sha} · ${when} · native`));
console.log('www/ ready');
