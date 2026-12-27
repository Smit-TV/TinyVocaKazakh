// Speaks Kazakh with ONNX Runtime Web, off the main thread. Written after the web demo of tiny-voca
// (https://github.com/n4ze3m/tiny-voca, Copyright 2026 Muhammed Nazeem, Apache License 2.0); changed: Kazakh text rules
// in JavaScript instead of Python, two models to choose from, the HD model in two parts.
//
// In: {type: "load", model}, {type: "speak", id, model, text, voice, speed} and {type: "stop"}.
// Out: progress, ready, sentence (its sound, as soon as it is made), done (the whole sound), empty, error.

const ORT = "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.20.1/dist/";
importScripts(ORT + "ort.wasm.min.js", "text.js");
ort.env.wasm.wasmPaths = ORT;
ort.env.wasm.numThreads = 1;

const VERSION = "1"; // raise it when the models change, so that browsers fetch them again
const FILES = { hd: ["model.onnx", "decoder.onnx"], standard: ["model.onnx"] };
const SIZE = { "hd/model.onnx": 12625088, "hd/decoder.onnx": 25487183, "standard/model.onnx": 21398935 };
const PAUSE = 0.2; // seconds between sentences
const PEAK = 0.95;
const models = {};

// Models are kept in the browser: a second visit does not download them again.
async function download(name, onBytes) {
  const url = `assets/${name}?v=${VERSION}`;
  let store = null;
  try {
    store = await caches.open("tiny-voca-kk-" + VERSION);
    const hit = await store.match(url);
    if (hit) return new Uint8Array(await hit.arrayBuffer());
  } catch (error) { store = null; }
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  const chunks = [];
  const reader = response.body.getReader();
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    onBytes(value.length);
  }
  const bytes = new Uint8Array(await new Blob(chunks).arrayBuffer());
  if (store) store.put(url, new Response(bytes)).catch(() => {});
  return bytes;
}

async function build(model) {
  const names = FILES[model].map((file) => `${model}/${file}`);
  const total = names.reduce((sum, name) => sum + SIZE[name], 0);
  let received = 0;
  const count = (bytes) => { received += bytes; postMessage({ type: "progress", model, progress: Math.min(1, received / total) }); };
  const [answer, ...files] = await Promise.all([fetch(`assets/${model}/model.json?v=${VERSION}`), ...names.map((name) => download(name, count))]);
  if (!answer.ok) throw new Error(`${model}/model.json: ${answer.status}`);
  const config = await answer.json();
  if (config.symbols.join(" ") !== KazakhText.SYMBOLS.join(" ")) throw new Error("the model has other symbols");
  const sessions = [];
  for (const bytes of files) sessions.push(await ort.InferenceSession.create(bytes, { executionProviders: ["wasm"] }));
  return { config, main: sessions[0], decoder: sessions[1] };
}

function load(model) {
  if (!models[model]) {
    models[model] = build(model);
    models[model].catch(() => { delete models[model]; }); // so that it can be tried again
  }
  return models[model];
}

const integers = (values, shape) => new ort.Tensor("int64", BigInt64Array.from(values, BigInt), shape);
const number = (value) => new ort.Tensor("float32", Float32Array.from([value]), [1]);

// The sounds of one sentence: more than one when it is too long for the model.
async function say(sentence, voice, speed, { config, main, decoder }) {
  const phones = KazakhText.phonemize(KazakhText.finish(sentence));
  if (!phones) return [];
  if (phones.ids.length <= config.max_tokens) {
    const shape = [1, phones.ids.length];
    const out = await main.run({
      tokens: integers(phones.ids, shape), stress: integers(phones.stress, shape), voice: integers([voice], [1]),
      speed: number(speed), pitch_shift: number(0), pitch_range: number(1),
    });
    const frames = out.durations.data.reduce((sum, value) => sum + Number(value), 0);
    if (frames <= config.max_frames) {
      const audio = decoder ? (await decoder.run({ frames: out.frames, start: integers([0], [1]) })).audio : out.audio;
      return [{ audio: Float32Array.from(audio.data), phonemes: phones.text }];
    }
  }
  const sounds = [];
  const parts = KazakhText.splitClause(sentence);
  if (!parts.length) throw new Error("one word is too long");
  for (const part of parts) sounds.push(...await say(part, voice, speed, { config, main, decoder }));
  return sounds;
}

function limitPeak(samples) {
  const loudest = samples.reduce((most, value) => Math.max(most, Math.abs(value)), 0);
  if (loudest > PEAK) for (let i = 0; i < samples.length; i++) samples[i] *= PEAK / loudest;
  return samples;
}

function join(chunks) {
  const whole = new Float32Array(chunks.reduce((sum, chunk) => sum + chunk.length, 0));
  let offset = 0;
  for (const chunk of chunks) { whole.set(chunk, offset); offset += chunk.length; }
  return whole;
}

async function speak({ id, model, text, voice, speed }) {
  const parts = await load(model);
  if (id !== wanted) return;
  const started = performance.now();
  const sampleRate = parts.config.sample_rate;
  const list = KazakhText.splitSentences(KazakhText.letterName(text));
  const chunks = [];
  let first = 0;
  for (let index = 0; index < list.length; index++) {
    const sounds = await say(list[index], voice, speed, parts);
    if (id !== wanted) return; // stopped, or something else is to be read
    if (!sounds.length) continue;
    if (chunks.length) sounds.unshift({ audio: new Float32Array(Math.trunc(PAUSE / speed * sampleRate)) });
    const audio = join(sounds.map((sound) => sound.audio));
    chunks.push(audio);
    if (!first) first = performance.now() - started;
    const heard = limitPeak(audio.slice());
    postMessage({ type: "sentence", id, audio: heard, sampleRate, progress: (index + 1) / list.length,
                  phonemes: sounds.map((sound) => sound.phonemes).filter(Boolean).join(" ") }, [heard.buffer]);
  }
  if (!chunks.length) { postMessage({ type: "empty", id }); return; }
  const audio = limitPeak(join(chunks));
  postMessage({ type: "done", id, audio, sampleRate, first, total: performance.now() - started }, [audio.buffer]);
}

// One request after another, in the order they came.
let queue = Promise.resolve();
let wanted = 0; // the request to be heard
onmessage = ({ data }) => {
  if (data.type === "load") {
    load(data.model).then(({ config }) => postMessage({ type: "ready", model: data.model, sampleRate: config.sample_rate }),
      (error) => postMessage({ type: "error", loading: true, model: data.model, message: String(error && error.message || error) }));
  } else if (data.type === "stop") {
    wanted = 0;
  } else if (data.type === "speak") {
    wanted = data.id;
    queue = queue.then(() => speak(data)).catch((error) =>
      postMessage({ type: "error", id: data.id, message: String(error && error.message || error) }));
  }
};
