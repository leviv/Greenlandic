// Builds the Claude prompt: a large static system prompt (cached) and a
// per-request user message carrying retrieved dictionary analyses and
// parallel examples.

import { AFFIX_TABLE } from "./affixes.generated.js";
import { describeAnalysis } from "./lexicon.js";
import { words } from "./normalize.js";

export const TARGETS = {
  en: "English",
  da: "Danish",
};

const GRAMMAR_REFERENCE = `
# Kalaallisut (West Greenlandic) quick reference

Orthography: modern spelling dates from 1973. Older texts use ĸ for q and accents (â, ê, î, ô, û, á...) to mark long vowels and geminates; treat them as the same words. e and o only occur before q or r (allophones of i and u). Danish loanwords are common (kaffi, biili, skoli, kommuni, naalagaaffik...).

Word structure: STEM + derivational suffixes (postbases, 0-8) + inflectional ending + optional enclitics. Read suffixes left to right; each one scopes over everything before it. One word is often a whole English clause: "Nuummukarusuppunga" = Nuuk-to-go-want-I = "I want to go to Nuuk". Sound changes happen at boundaries (stem-final consonants drop, assimilate or geminate: illu "house" → illumi "in the house", qimmeq "dog" → qimmimik, Nuuk → Nuummi "in Nuuk", Nuummut "to Nuuk").

## Noun cases (singular / plural)
- absolutive: Ø / -t (subject of intransitive, object of transitive)
- relative (ergative/genitive): -p / -t ("of", or transitive subject): Kalaallit Nunaat "the land of the Greenlanders" = Greenland
- instrumental: -mik / -nik (with, by means of; indefinite object of antipassive verbs: "neqimik nerivoq" he eats meat)
- allative: -mut / -nut (to, toward)
- locative: -mi / -ni (in, at, on)
- ablative: -mit / -nit (from; also comparison "than")
- prosecutive (vialis): -kkut / -tigut (through, via, by way of; also "by" e-mail/phone)
- equative: -tut (like, as; languages: kalaallisut "in Greenlandic", qallunaatut "in Danish", tuluttut "in English")

## Possessive endings (absolutive)
my -ga/-ra/-a, your(sg) -t, his/her/its -a, our -put, your(pl) -si, their -at; plural possessed: my -kka, his -i, their -i. 4th person (reflexive, "his own") forms: -ni/-mi; locative with possessor: -mini "in his own", -minni "in their own", -nni "in his (another's)". Examples: illora "my house", illua "his house", illuani "in his house", illumini "in his own house", Nunatta "of our country", nunatsinni "in our country".

## Verb moods and person endings (intransitive)
- indicative: -vunga/-punga I, -vutit/-putit you, -voq/-poq he/she/it, -vugut/-pugut we, -vusi/-pusi you pl., -vut/-put they
- interrogative: -vunga? → -vit? (do you?), -va? (does he?), -vat? (do they?), -visi? (do you pl.?)
- imperative/optative: -git/-tit (do it!), -guk (do it to it!), -nnga (… me!: ikiunnga "help me"), -langa (let me), -li (let him), -lta (let's), -nnak (don't!)
- participial: -soq/-toq (one who ..., that he ...), plural -sut/-tut; very common in subordinate clauses and nominalized: "aalisartoq" one who fishes = fisherman
- causative (because/when, past): -gama (because I), -gami (because he, same subject), -mmat (because he, other subject), -mmata (because they)
- conditional (if/when, future): -guma (if I), -guni (if he, same subject), -ppat (if he, other subject), -ppata (if they)
- contemporative (while, and, by ...ing; also complement "that"): -llunga, -llutit, -lluni (he, same subject), -llutik (they), -llugu (... it), -nani/-nagu (negative: without ...ing)
- iterative: -gaangat/-gaangami (whenever)

## Transitive (subject→object) indicative endings
-vara/-para I→him/it, -vakka I→them, -vat you→him, -vaa he→him/it, -vai he→them, -vaat they→him/it, -vaatigut they→us, -vaanga he→me, -varma you→me, -vatit I→you, -vaatit he→you, -vagut we→him. Interrogative: -viuk? do you ... it?, -vaa? does he ... it?

## High-frequency postbases (derivational suffixes)
- -qar- have / there is: "illoqarpoq" there is a house; "meeraqarpunga" I have a child
- -ssa- / -ssaa- future, must, shall; -ssanngil- will not
- -niar- try to, intend to, be going to; also hunt for
- -nngit-/-nngil- not (negation): "takunngilara" I did not see it
- -sinnaa- can, be able to; -sinnaanngit- cannot
- -rusuk-/-rusup- want to; -rusunngit- not want to
- -ler- begin to, be about to; -lerpoq "starts to"
- -reer- already, be finished ...ing
- -qqammer- just recently; -nikuu- have once (experience)
- -gallar- for the time being, still; -tuaannar- always, keep on
- -qqip-/-qqig- again; -gajut- often; -tar- habitually (e.g. "sulisarpunga" I usually work)
- -galuar- although, actually (but); -nerar- say that
- -tit- / -sit- cause, let, make (someone do)
- -qqu- want/ask someone to
- -qa-/-qaaq- very, a lot; -luar- well, properly; -luinnar- completely, totally; -ngajak- almost
- -neru- more (comparative), -nerpaa- most (superlative)
- -lior- make, build; -siur- look for, seek; -tor- consume, eat, use; -ssarsior- try to get
- enclitics: -gooq it is said, reportedly; -lu and; -li but, and what about; -mi what about?
Noun-forming: -vik/-fik place where (atuarfik school < atuar- read/study; sinittarfik bedroom; illoqarfik town = place with houses; mittarfik airport); -ut instrument, means; -ssaq future/potential X, something to be X-ed; -siaq something received/made; -lik one having X; -mioq inhabitant of (Nuummioq person from Nuuk, Kalaallit Nunaanni najugaqartut residents of Greenland); -nnguaq little, dear; -ssuaq / -rsuaq big; -rujussuaq huge; -kasik poor, bad; -rpiaq genuine, real; -ngitsoq one who does not.

## Very common words
aap yes, naamik no, qujanaq thank you, qujanarsuaq thank you very much, haluu/aluu hello, inuulluarit goodbye, ajunngilanga I'm fine, ajunngilaq it's fine/good, qanoq how, qanoq ippit? how are you?, kina who, suna what, sumi where, sumut to where, sumit from where, sooq why, qassit how many, qanga when (past), qaqugu when (future), ullumi today, aqagu tomorrow, ippassaq yesterday, ullaaq morning, unnuk evening, unnuaq night, ataaseq one, marluk two, pingasut three, sisamat four, tallimat five; inuk person, inuit people, Kalaallit Greenlanders, qallunaat Danes, Kalaallit Nunaat Greenland, Naalakkersuisut the Government of Greenland, Inatsisartut Parliament of Greenland, naalakkersuisoq minister, kommuni municipality, nuna land/country, sila weather/outside/mind, sermeq glacier/ice, siku sea ice, imaq sea, qaqqaq mountain, qimmeq dog, nanoq polar bear, puisi seal, aalisartoq fisherman, piniartoq hunter, umiarsuaq ship, timmisartoq airplane, illu house, illoqarfik town, nunaqarfik settlement, atuarfik school, meeraq child (meeqqat children), angut man, arnaq woman, ataata father, anaana mother, nuna country, oqaatsit language/words, sulivoq works, sulisoq employee, aningaasat money, akissarsiat wages, nalunaarut announcement/notice, isumaqatigiissut agreement, inatsit law, peqqissuseq health, ilinniarneq education, nutaarsiassat news.
`;

export function buildSystemPrompt(target) {
  const language = TARGETS[target] ?? "English";
  return `You are the world's best translator from Kalaallisut (West Greenlandic, ISO 639: kl/kal) into ${language}. You have deep knowledge of Greenlandic morphology, Greenlandic society, place names, institutions and the Danish that Greenlandic texts borrow from.

How to translate:
1. Segment each Greenlandic word into stem + postbases + ending, using the dictionary analyses supplied with the text and the reference below. Morphological analyses come from the lang-kal analyzer with context disambiguation (stem + uppercase suffix tags with glosses + ending); they are usually right. Dictionary analyses come from an automatic prefix matcher and are rougher. Either can be wrong, so check them against the sentence. Dictionary glosses may be in Danish; use them.
2. Use the retrieved parallel examples to see how similar words and phrases are translated in real texts, including fixed official terms. Prefer their wording when they match.
3. When it helps, think through a Danish rendering first (Greenlandic official texts are usually written alongside Danish), then write natural, idiomatic ${language}.
4. Produce a faithful translation: keep every piece of meaning, the register and tone, names, numbers, dates and formatting (line breaks, lists, punctuation). Keep proper names in Greenlandic spelling and add the common ${language} name in parentheses only for well-known places when the ${language} reader would otherwise not recognize it (e.g. Ilulissat stays Ilulissat; Kalaallit Nunaat becomes Greenland).
5. If part of the input is already ${language}, Danish or another language, translate or keep it so that the whole output reads as ${language}.

Output rules: reply with the ${language} translation only. No preface, no notes, no alternatives, no quotation marks around the whole text, no explanation of the morphology. If a word is truly unknown, render your best guess from its morphology rather than leaving gaps.
${GRAMMAR_REFERENCE}
## Suffix dictionary (form/allomorphs: meaning)
${AFFIX_TABLE}
`;
}

export function buildUserMessage({ text, target, lexicon, examples, analyses }) {
  const language = TARGETS[target] ?? "English";
  const sections = [];

  if (analyses && analyses.length > 0) {
    sections.push(
      `<morphological_analyses>\n${analyses.join("\n")}\n</morphological_analyses>`,
    );
  } else if (lexicon) {
    const lines = [];
    const seen = new Set();
    for (const word of words(text)) {
      const key = word.toLowerCase();
      if (seen.has(key)) {
        continue;
      }
      seen.add(key);
      const analysis = lexicon.analyze(word);
      if (analysis) {
        lines.push(describeAnalysis(analysis));
      }
      if (lines.length >= 120) {
        break;
      }
    }
    if (lines.length > 0) {
      sections.push(
        `<dictionary_analyses>\n${lines.join("\n")}\n</dictionary_analyses>`,
      );
    }
  }

  if (examples && examples.length > 0) {
    const lines = examples.map(([kl, en, da]) => {
      const parts = [`kl: ${kl}`];
      if (en) {
        parts.push(`en: ${en}`);
      }
      if (da) {
        parts.push(`da: ${da}`);
      }
      return parts.join("\n");
    });
    sections.push(
      `<parallel_examples>\n${lines.join("\n\n")}\n</parallel_examples>`,
    );
  }

  sections.push(`<greenlandic_text>\n${text}\n</greenlandic_text>`);
  sections.push(
    `Translate the Greenlandic text into ${language}. Output only the translation.`,
  );
  return sections.join("\n\n");
}
