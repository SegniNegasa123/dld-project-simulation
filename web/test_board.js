// Cross-check: the browser engine (web/src/engine.js) against the Python board model.
// Replays every reference sequence in web/board.json (CANCEL, then items and coins in
// both orders) and compares all six LEDs after every press.
// usage: node web/test_board.js
import fs from "node:fs";
import { BoardSim } from "./src/engine.js";

const data = JSON.parse(fs.readFileSync(new URL("./board.json", import.meta.url), "utf8"));
const sim = new BoardSim(data);
let presses = 0, bad = 0;
for (const seq of data.reference) {
  for (const [name, want] of seq) {
    sim.press(name, true);
    const got = sim.press(name, false).lit;
    presses++;
    for (const k of Object.keys(want)) {
      if (got[k] !== want[k]) {
        bad++;
        if (bad < 10) console.log(`mismatch after ${name}: LED ${k} is ${got[k]}, Python says ${want[k]}`);
      }
    }
  }
}
// power-on clears the memory; the board is dark when switched off
sim.press("SW4", true); sim.press("SW4", false);
if (!sim.setPower(true).lit.POWER || sim.result.ff("U1:0") !== 0) { bad++; console.log("power-on reset failed"); }
if (Object.values(sim.setPower(false).lit).some(Boolean)) { bad++; console.log("LEDs lit with the power off"); }
console.log(`3D simulator engine vs Python board model: ${data.reference.length} sequences, ${presses} presses, ${bad} mismatches`);
process.exit(bad ? 1 : 0);
