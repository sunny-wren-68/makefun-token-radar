// Token radar — entry point (Node 22, standard library only).
//
// What this program does, in order:
//   1. Finds the sealed snapshot (--input <file|dir>, default /input/snapshot.json).
//   2. Scores it with the radar-2 model in lib/model.ts: every watchlist protocol plus the
//      early pre-token rows, each implied value built from a base multiple calibrated per
//      category from the snapshot's own live-token protocols.
//   3. Refuses to hand in a board the gate would refuse (boardIssue), so a bad run fails
//      here, loudly, instead of at submission time.
//   4. Writes board.json and data.js, copies dashboard/ and screenshots/ across, and
//      finishes with dossier.json — written last, because the scorer rebuilds it from
//      this output directory and compares the bytes.
//
// Outside the grader's container, MAKEFUN_OUTPUT_DIR stands in for /output:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts --input <snapshot.json>

import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { boardIssue, buildRadar, dataScript, parseSnapshot } from './lib/model.ts';
import { buildDossier } from './vendor/makefun-board.ts';

const repoDir = fileURLToPath(new URL('.', import.meta.url));

// The scorer's caps for the dossier (the kit's gate values): the text cap shapes the
// dossier's bytes; the screenshot caps bound what may be handed in.
const DOSSIER_TEXT_MAX_BYTES = 65_536;
const DOSSIER_SCREENSHOT_CAPS = { max: 4, max_bytes: 524_288 };
const DOSSIER_DASHBOARD_CAPS = { max_files: 400, max_bytes: 4_194_304 };
const SCREENSHOT_NAME = /^[A-Za-z0-9_][A-Za-z0-9._-]{0,127}$/;

/** One `--name value` or `--name=value` argument, else the fallback. */
function readArg(name: string, fallback: string): string {
  const argv = process.argv.slice(2);
  const at = argv.indexOf(`--${name}`);
  if (at !== -1 && at + 1 < argv.length) return argv[at + 1]!;
  const inline = argv.find((a) => a.startsWith(`--${name}=`));
  return inline === undefined ? fallback : inline.slice(name.length + 3);
}

function fail(message: string, code: number): never {
  process.stderr.write(`token radar: ${message}\n`);
  process.exit(code);
}

// --- locate and load the snapshot -------------------------------------------------

const inputArg = readArg('input', '/input');
const snapshotPath = inputArg.endsWith('.json') ? inputArg : join(inputArg, 'snapshot.json');
if (!existsSync(snapshotPath)) {
  fail(`no snapshot at ${snapshotPath}: pass --input <snapshot.json|directory> or mount the sealed /input`, 2);
}
const outputDir = readArg('output', process.env.MAKEFUN_OUTPUT_DIR ?? '/output');

const snapshot = parseSnapshot(readFileSync(snapshotPath, 'utf8'));
const { board, radar } = buildRadar(snapshot);

// The board must satisfy the gate's own shape before anything is written: full
// watchlist coverage, ranks 1..N, implied values non-increasing, sane farm plans.
const issue = boardIssue(board, snapshot);
if (issue !== null) fail(`the model wrote a board the gate refuses: ${issue}`, 1);

// --- write the board and the dashboard's data -------------------------------------

mkdirSync(outputDir, { recursive: true });
writeFileSync(join(outputDir, 'board.json'), `${JSON.stringify({ rows: board })}\n`);
writeFileSync(join(outputDir, 'data.js'), dataScript(radar));

/** Copy a directory's regular files into the output, skipping dotfiles; returns the names copied. */
function copyTree(from: string, to: string): string[] {
  if (!existsSync(from)) return [];
  mkdirSync(to, { recursive: true });
  const copied: string[] = [];
  for (const name of readdirSync(from).sort()) {
    if (name.startsWith('.')) continue;
    const source = join(from, name);
    if (!statSync(source).isFile()) continue;
    copyFileSync(source, join(to, name));
    copied.push(name);
  }
  return copied;
}

const dashboardFiles = copyTree(join(repoDir, 'dashboard'), join(outputDir, 'dashboard'));
const screenshots = copyTree(join(repoDir, 'screenshots'), join(outputDir, 'screenshots'));
if (screenshots.length < 3) {
  fail(`screenshots/ holds ${screenshots.length} image${screenshots.length === 1 ? '' : 's'}: hand in 3 — the board, a detail view and a filtered view`, 1);
}
for (const name of screenshots) {
  if (!SCREENSHOT_NAME.test(name)) {
    fail(`screenshots/${name}: a name is letters, digits and . _ -, 1 to 128 characters`, 1);
  }
}

// --- the dossier, last -------------------------------------------------------------

writeFileSync(
  join(outputDir, 'dossier.json'),
  buildDossier(outputDir, {
    text_max_bytes: DOSSIER_TEXT_MAX_BYTES,
    screenshots: DOSSIER_SCREENSHOT_CAPS,
    dashboard: DOSSIER_DASHBOARD_CAPS,
  }),
);

const top = board[0]!;
process.stdout.write(
  `token radar: ${snapshot.protocols.length} protocols, ${snapshot.watchlist.length} on the watchlist, ` +
    `${board.length} rows scored (${radar.early_size} early, ${radar.live_size} live set aside)\n` +
    `token radar: top of the board is ${top.name} at $${top.implied_value_usd.toLocaleString('en-US')} implied ` +
    `(category multiple ${top.model.base_multiple}x, global live median ${radar.global_multiple}x)\n` +
    `token radar: wrote board.json, data.js, dashboard (${dashboardFiles.length} files), ` +
    `screenshots (${screenshots.length} images) and dossier.json in ${outputDir}\n`,
);
