import fs from "node:fs";
import { Lexicon, describeAnalysis } from "../src/core/lexicon.js";
import { greenlandicScore } from "../src/core/detect.js";
const lex = new Lexicon(JSON.parse(fs.readFileSync("build/data/lexicon.json")));
for (const w of ["Kalaallit","Nunaanni","najugaqarpunga","Nuummukarusuppunga","qimmimik","takunngilara","Naalakkersuisut","ataatsimiinnissaminnut","aalajangiipput","illoqarfimmi","aallarniarpunga","aqagu"]) {
  const a = lex.analyze(w); console.log(a ? describeAnalysis(a) : w + ": —");
}
for (const t of ["Kalaallit Nunaanni najugaqarpunga.","The quick brown fox jumps over the lazy dog.","Det er en dejlig dag i dag og vi skal ud.","Naalakkersuisut ataatsimiinnissaminnut aalajangiipput aqagu.", "Qatanngutigiit Nuummi najugaqarput"]) console.log(greenlandicScore(t).toFixed(2), t);
