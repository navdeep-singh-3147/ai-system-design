/**
 * How do two real tokenizers cut words, numbers, code and other languages?
 *
 * Page:   Tokenizers
 * Run:    npm install          (once, installs gpt-tokenizer)
 *         node tokenizers.js
 *
 * A model does not read letters. It reads tokens: pieces from a fixed list.
 *
 *   Example: "strawberry" becomes  st | raw | berry
 *   The model sees three numbers and no letters. That is why "How many r?" is hard for it.
 *
 * cl100k  the older list, with about 100,000 pieces
 * o200k   the newer list, with about 200,000 pieces
 *
 * What to look for: the older list needs 197 tokens for a message in Tamil and 23 in English.
 * You pay for tokens, so the same message costs more than eight times as much.
 */

const older = require("gpt-tokenizer/cjs/encoding/cl100k_base");
const newer = require("gpt-tokenizer/cjs/encoding/o200k_base");

/** Number of tokens. Example: count(newer, "lowest") is 1. */
const count = (tokenizer, text) => tokenizer.encode(text).length;

/** Show where a text is cut. Example: cuts(newer, "unbelievable") is "un|bel|ievable". */
const cuts = (tokenizer, text) =>
  tokenizer
    .encode(text)
    .map((token) => JSON.stringify(tokenizer.decode([token])).slice(1, -1)) // a new line as \n
    .join("|");

const title = (text) => console.log(`\n${text}`);

// --- 1. Words and numbers ------------------------------------------------------------------------
// A space before a word belongs to the token. So "Bengaluru" and " Bengaluru" are cut differently.
// Numbers are cut into groups of three from the LEFT: 1234567 -> 123|456|7. For us it is 1|234|567.

title("1. Words and numbers (the lines | show the cuts)");
const words = [
  "strawberry",
  " strawberry",
  "1234567",
  "1,234,567",
  "3.14159",
  "unbelievable",
  "Bengaluru",
  " Bengaluru",
  "lowest",
  "low",
  "est",
  "    return x",
  "\n    return x",
  "\n\n\n\n",
];
for (const word of words) {
  const shown = JSON.stringify(word).padEnd(20);
  console.log(`${shown}newer: ${cuts(newer, word).padEnd(24)}older: ${cuts(older, word)}`);
}

// Dates and order numbers are cut in places that have no meaning. So models copy them wrongly.
for (const id of ["2026-12-31", "31/12/2026", "4500088213", "INC-88213"]) {
  console.log(`${JSON.stringify(id).padEnd(20)}newer: ${cuts(newer, id)}`);
}

// --- 2. The same message in five languages -------------------------------------------------------

title("2. The same message in five languages");
const message = {
  English:
    "The parcel will arrive tomorrow between nine and eleven. Please keep the invoice ready, " +
    "because the driver needs your signature.",
  Hindi:
    "पार्सल कल नौ से ग्यारह बजे के बीच पहुँचेगा। कृपया चालान तैयार रखें, " +
    "क्योंकि ड्राइवर को आपके हस्ताक्षर चाहिए।",
  Tamil:
    "பார்சல் நாளை ஒன்பது முதல் பதினொரு மணிக்குள் வந்து சேரும். ஓட்டுநருக்கு உங்கள் " +
    "கையொப்பம் தேவை என்பதால், விலைப்பட்டியலைத் தயாராக வைத்திருக்கவும்.",
  Hinglish:
    "Parcel kal nau se gyarah baje ke beech pahunchega. Please invoice ready rakhiye, " +
    "kyunki driver ko aapke signature chahiye.",
  German:
    "Das Paket kommt morgen zwischen neun und elf Uhr. Bitte halten Sie die Rechnung bereit, " +
    "weil der Fahrer Ihre Unterschrift braucht.",
};
console.table(
  Object.entries(message).map(([language, text]) => ({
    language,
    words: text.split(/\s+/).length,
    characters: text.length,
    bytes: Buffer.byteLength(text),
    "tokens newer": count(newer, text),
    "tokens older": count(older, text),
  })),
);

// --- 3. The same table in three formats ----------------------------------------------------------
// 20 orders. JSON repeats the column names in each row, CSV writes them once.
//   Example: {"order_id":20931,"status":"in_transit"}   against   20931,in_transit

title("3. The same 20 orders in three formats");
const orders = Array.from({ length: 20 }, (_, i) => ({
  order_id: 20931 + i,
  status: "in_transit",
  city: "Mumbai",
  amount: 1499 + i,
}));
const csvRows = orders.map((order) => Object.values(order).join(","));
const formats = {
  "JSON with spaces": JSON.stringify(orders, null, 2),
  "JSON compact": JSON.stringify(orders),
  CSV: ["order_id,status,city,amount", ...csvRows].join("\n"),
};
for (const [format, text] of Object.entries(formats)) {
  console.log(`${format.padEnd(20)}${count(newer, text)} tokens`);
}

// --- 4. Code and emoji ---------------------------------------------------------------------------

title("4. Code and emoji");
const code = 'def add(a, b):\n    """Add two numbers."""\n    return a + b\n';
console.log(`code: ${count(newer, code)} tokens: ${cuts(newer, code)}`);

// One picture on the screen can be several signs: woman + invisible joiner + laptop.
console.log(`🙂: ${count(newer, "🙂")} token, 👩‍💻: ${count(newer, "👩‍💻")} tokens`);
