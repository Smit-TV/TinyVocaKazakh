// Kazakh text -> the ids and stress marks the models take: tiny_voca_kk/text.py and tokens.py in JavaScript.
// Keep them alike; tests/test_web.py compares the two. The token layout comes from tiny-voca-ru (Apache License 2.0).
(function (root) {
  "use strict";
  const SPECIALS = ["<pad>", "<bos>", "<eos>", "<sp>", "<unk>"];
  const PUNCTUATION = [",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…"];
  const PHONES = ("p pʲ b bʲ t tʲ d dʲ k kʲ ɡ ɡʲ f fʲ v vʲ s sʲ z zʲ ʂ ʐ ɕ x xʲ ts tɕ m mʲ n nʲ l lʲ r rʲ j " +
                  "a o e i u ɨ ɐ ə").split(" ");
  const SYMBOLS = [...SPECIALS, ...PUNCTUATION, ...PHONES];
  const ID = new Map(SYMBOLS.map((symbol, index) => [symbol, index]));
  const PHONE_SET = new Set(PHONES);
  const MARKS = new Set(PUNCTUATION);

  // ---- letters to sounds ----
  const BACK = new Set("аоұыяё");
  const FRONT = new Set("әеөүіэ");
  const VOWEL_LETTERS = new Set("аоұыяёәеөүіэиую");
  const SOFTENABLE = { "б": "b", "п": "p", "т": "t", "д": "d", "ф": "f", "в": "v", "с": "s", "з": "z",
                       "х": "x", "һ": "x", "м": "m", "н": "n", "л": "l", "р": "r" };
  const FIXED = { "қ": "k", "ғ": "ɡ", "ң": "ɕ", "ж": "ʐ", "ш": "ʂ", "щ": "ʂ", "ц": "ts", "ч": "tɕ", "й": "j" };
  const VOWEL = { "а": "a", "ә": "ɐ", "е": "e", "э": "e", "і": "i", "ы": "ɨ", "о": "o", "ө": "ə", "ұ": "u", "ү": "u" };
  const LATIN = {};
  ["а", "б", "к", "д", "е", "ф", "г", "х", "и", "ж", "к", "л", "м", "н", "о", "п", "қ", "р", "с", "т", "у", "в", "у",
   "кс", "ы", "з"].forEach((letters, index) => { LATIN[String.fromCharCode(97 + index)] = letters; });
  const LETTERS = new Set("аәбвгғдеёжзийкқлмнңоөпрстуұүфхһцчшщъыіьэюя");

  function frontWord(letters) {
    const has = (set) => letters.some((letter) => set.has(letter));
    if (has(FRONT) && !has(BACK)) return true;
    return !has(BACK) && !has(FRONT) && letters.includes("и") && !letters.some((letter) => "қғу".includes(letter));
  }

  // Sounds of one lowercase word, each with its stress (1 on the last vowel).
  function wordPhones(text) {
    const word = [...[...text].map((ch) => LATIN[ch] || ch).join("")].filter((ch) => LETTERS.has(ch));
    if (!word.length) return [];
    const front = frontWord(word);
    const units = []; // [sound, is the vowel a front one; null for a consonant]
    word.forEach((ch, i) => {
      const prev = i ? word[i - 1] : "";
      const next = i + 1 < word.length ? word[i + 1] : "";
      const afterVowel = VOWEL_LETTERS.has(prev);
      if (VOWEL[ch]) {
        if (ch === "е" && (i === 0 || afterVowel || "ьъ".includes(prev))) units.push(["j", null]);
        units.push([VOWEL[ch], FRONT.has(ch)]);
      } else if (ch === "и") {
        if (afterVowel) units.push(["j", null]);
        else if (next && !VOWEL_LETTERS.has(next) && !"ьъ".includes(next)) units.push(["i", true]);
        else units.push([front ? "i" : "ɨ", front], ["j", null]);
      } else if (ch === "у") units.push(["u", front]);
      else if ("юяё".includes(ch)) {
        units.push(["j", null], [{ "ю": "u", "я": "a", "ё": "o" }[ch], ch === "ю" ? front : false]);
      } else if (ch === "к" || ch === "г" || SOFTENABLE[ch] || FIXED[ch]) units.push([ch, null]);
    });
    const known = (unit) => unit[1] !== null;
    const out = units.map(([sound, vowel], i) => {
      if (vowel !== null || sound === "j") return [sound, 0];
      if (FIXED[sound]) return [FIXED[sound], 0];
      const near = units.slice(i + 1).find(known) || units.slice(0, i).reverse().find(known);
      const soft = near ? near[1] : front;
      const base = sound === "к" ? "k" : sound === "г" ? "ɡ" : SOFTENABLE[sound];
      return [base + (soft ? "ʲ" : ""), 0];
    });
    for (let i = out.length - 1; i >= 0; i--) if (known(units[i])) { out[i][1] = 1; break; }
    return out.filter(([sound], i) => !(sound === "j" && i && out[i - 1][0] === "j"));
  }

  // ---- numbers ----
  const ONES = ["", "бір", "екі", "үш", "төрт", "бес", "алты", "жеті", "сегіз", "тоғыз"];
  const TENS = ["", "он", "жиырма", "отыз", "қырық", "елу", "алпыс", "жетпіс", "сексен", "тоқсан"];
  const SCALES = [[1e12, "триллион"], [1e9, "миллиард"], [1e6, "миллион"], [1000, "мың"]];

  function underThousand(n) {
    const hundreds = Math.floor(n / 100), tens = Math.floor((n % 100) / 10);
    return [...(hundreds ? [ONES[hundreds], "жүз"] : []), TENS[tens], ONES[n % 10]].filter(Boolean);
  }

  function numberWords(n) {
    if (n === 0) return "нөл";
    const words = [];
    for (const [value, name] of SCALES) {
      if (n >= value) words.push(...underThousand(Math.floor(n / value)), name);
      n %= value;
    }
    return [...words, ...underThousand(n)].join(" ");
  }

  function digits(run, plus) {
    if (run.length > (plus ? 9 : 15) || (run[0] === "0" && run.length > 1)) {
      return [...run].map((digit) => ONES[Number(digit)] || "нөл").join(" ");
    }
    return numberWords(Number(run));
  }

  function normalize(text) {
    return text.toLowerCase()
      .replace(/[«»“”„]/g, '"').replace(/–/g, "—").replace(/‐/g, "-").replace(/\.\.\./g, "…")
      .replace(/(?<![0-9])[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+(?![0-9])/g, (number) => number.replace(/[^0-9]/g, ""))
      .replace(/([0-9])[.,:](?=[0-9])/g, "$1 ")
      .replace(/([0-9])\s*%/g, "$1 пайыз")
      .replace(/[0-9]+/g, (run, at, whole) => " " + digits(run, whole[at - 1] === "+") + " ")
      .replace(/(?<=[\p{L}\p{N}_])-(?=[\p{L}\p{N}_])/gu, " ")
      .replace(/-/g, " ").replace(/\s+/g, " ").trim();
  }

  function pieces(text) {
    const out = [];
    let words = [];
    const flush = () => { if (words.length) out.push([false, words]); words = []; };
    for (const token of normalize(text).match(/[\p{L}\p{N}_]+|[,.?!;:"'()—…]/gu) || []) {
      if (MARKS.has(token)) { flush(); out.push([true, token]); }
      else {
        const phones = wordPhones(token);
        if (phones.length) words.push(phones);
      }
    }
    flush();
    return out;
  }

  // ---- sounds to tokens ----
  const TERMINAL = new Set(".!?");
  const PAUSES = new Set(",;:—");

  // {ids, stress, text}, or null when there is nothing to pronounce.
  function phonemize(text) {
    const list = pieces(text);
    const lastSpeech = list.reduce((last, [mark], index) => (mark ? last : index), -1);
    if (lastSpeech < 0) return null;
    const symbols = ["<bos>"], stress = [0];
    let seen = false;
    const push = (symbol, level) => { symbols.push(symbol); stress.push(level); };
    const lastOne = () => { for (let i = symbols.length - 1; i >= 0; i--) if (symbols[i] !== '"') return symbols[i]; };
    const ended = () => PAUSES.has(lastOne()) || TERMINAL.has(lastOne());
    const popPauses = (which) => {
      while (symbols.length > 1 && which.has(symbols[symbols.length - 1])) { symbols.pop(); stress.pop(); }
    };
    list.forEach(([mark, value], index) => {
      if (!mark) {
        for (const word of value) {
          if (PHONE_SET.has(symbols[symbols.length - 1])) push("<sp>", 0);
          for (const [phone, level] of word) push(phone, level);
          seen = true;
        }
        return;
      }
      const speechFollows = index < lastSpeech;
      let token = value;
      if (value === "'") return;
      if (value === "(" || value === ")" || value === "—") {
        if (!(seen && speechFollows) || ended()) return;
        token = ",";
      } else if (value === "…") {
        if (speechFollows) {
          if (!seen || ended()) return;
          token = ",";
        } else {
          if (list.slice(index + 1).some(([other, sign]) => other && (sign === "!" || sign === "?"))) return;
          token = ".";
        }
      } else if (TERMINAL.has(value) && speechFollows) {
        if (!seen || ended()) return;
        token = ",";
      }
      if (PAUSES.has(token)) {
        if (!seen) return;
        if ((token === ";" || token === ":") && symbols[symbols.length - 1] === ",") popPauses(new Set(","));
        if (ended()) return;
      } else if (TERMINAL.has(token)) {
        popPauses(PAUSES);
        if (TERMINAL.has(lastOne())) return;
      }
      if (symbols[symbols.length - 1] !== token) push(token, 0);
    });
    push("<eos>", 0);
    const shown = list.map(([mark, value]) => mark ? value
      : value.map((word) => word.map(([phone, level]) => (level ? "ˈ" : "") + phone).join("")).join(" ")).join(" ");
    return { ids: symbols.map((symbol) => ID.get(symbol)), stress, text: shown };
  }

  // ---- sentences ----
  const SENTENCE_END = /(?<=[.!?…]["')\]»“]?)\s+(?=["'(\[«„]?\+?[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ0-9])/u;
  const ABBREVIATION = new RegExp("(?<![\\p{L}\\p{N}_])(?:тыс|млн|млрд|руб|коп|долл|ул|пр|просп|пер|наб|пл|обл|кв|корп|" +
    "стр|рис|табл|см|ср|напр|проф|акад|доц|им|св|гр|тел|др|т\\.\\s?е|т\\.\\s?д|т\\.\\s?п|т\\.\\s?к|т\\.\\s?н|" +
    "г|д|п|т|ч|р|в|с|н)\\.$", "iu");
  const INITIAL = /(?<![\p{L}\p{N}_])[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ]\.$/u;

  function splitSentences(text) {
    const parts = [];
    let current = "";
    for (const piece of text.replace(/[\s\ufeff]+/g, " ").trim().split(SENTENCE_END)) {
      current = current ? current + " " + piece : piece;
      const plain = current.replaceAll("+", "");
      if (!ABBREVIATION.test(plain) && !INITIAL.test(plain)) { parts.push(current); current = ""; }
    }
    if (current) parts.push(current);
    return parts.filter((part) => /[\p{L}\p{N}]/u.test(part));
  }

  // The parts of a sentence that is too long: at commas, or else in half. Empty for a single word.
  function splitClause(text) {
    const clauses = text.split(/(?<=[,;:—])\s+/);
    if (clauses.length > 1) return clauses;
    const words = text.split(" ");
    if (words.length < 2) return [];
    const half = Math.ceil(words.length / 2);
    return [words.slice(0, half).join(" "), words.slice(half).join(" ")];
  }

  const NAMES = {
    "а": "а", "ә": "ә", "б": "бэ", "в": "вэ", "г": "гэ", "ғ": "ғы", "д": "дэ", "е": "е", "ё": "ё", "ж": "жэ",
    "з": "зэ", "и": "и", "й": "қысқа и", "к": "кә", "қ": "қы", "л": "эл", "м": "эм", "н": "эн", "ң": "ың",
    "о": "о", "ө": "ө", "п": "пэ", "р": "эр", "с": "эс", "т": "тэ", "у": "у", "ұ": "ұ", "ү": "ү", "ф": "эф",
    "х": "ха", "һ": "һа", "ц": "цэ", "ч": "че", "ш": "ша", "щ": "ща", "ъ": "айыру белгісі", "ы": "ы", "і": "і",
    "ь": "жіңішкелік белгісі", "э": "э", "ю": "ю", "я": "я",
  };
  const letterName = (text) => NAMES[text.trim().replace(/[.)]+$/, "").toLowerCase()] || text;

  // With an end mark: without one the last word is cut short.
  function finish(text) {
    const body = text.trim();
    return /[.!?…,;:]$/.test(body) ? body : body + ".";
  }

  root.KazakhText = { SYMBOLS, phonemize, normalize, splitSentences, splitClause, letterName, finish };
})(typeof self === "undefined" ? globalThis : self);
