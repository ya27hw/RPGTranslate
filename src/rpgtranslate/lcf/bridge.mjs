// One JSON request per line. No game path, filename or executable crosses this boundary.
// rpgrt's default Latin-1 mapping carries raw bytes. Python handles the actual code page.
import {createInterface} from "node:readline";
import {
  decodeDatabase, encodeDatabase, decodeMapUnit, encodeMapUnit, decodeTreeMap, encodeTreeMap,
  EventCommandCode as C, TreeMapMapType,
} from "rpgrt";

const codecs = {
  ldb: [decodeDatabase, encodeDatabase],
  lmu: [decodeMapUnit, encodeMapUnit],
  lmt: [decodeTreeMap, encodeTreeMap],
};

const fields = {
  actors: {name: "name", title: "term", skillName: "menu"},
  classes: {name: "term"},
  items: {name: "item", description: "description"},
  skills: {name: "skill", description: "description", usingMessage1: "message", usingMessage2: "message"},
  enemies: {name: "enemy"},
  states: {
    name: "term", messageActor: "message", messageEnemy: "message",
    messageAlready: "message", messageAffected: "message", messageRecovery: "message",
  },
};

function collect(format, data, warnings) {
  const slots = new Map();
  const summaries = [];
  function add(key, kind, record, property) {
    const text = record[property];
    if (typeof text !== "string" || /^ *$/.test(text)) return;
    if (/[\x00-\x1f\x7f]/.test(text)) {
      warnings.add("LCF fields containing control bytes were left unchanged.");
      return;
    }
    if (slots.size >= 200000 || text.length > 65536) throw Error("LCF text limit exceeded");
    if (slots.has(key)) throw Error("Duplicate LCF text address");
    slots.set(key, {kind, text, set(value) {record[property] = value;}});
  }

  function commands(prefix, list) {
    // Keep one slot per existing command, including message continuation lines.
    // This preserves event indices and the exact number of dialogue/choice rows.
    const choices = new Map();
    for (const [i, cmd] of list.entries()) {
      const key = prefix + "/commands/" + i;
      switch (cmd.code) {
        case C.ShowMessage:
        case C.ShowMessage2:
          add(key, "dialogue", cmd, "string");
          break;
        case C.ChangeHeroName:
          add(key, "name", cmd, "string");
          break;
        case C.ChangeHeroTitle:
          add(key, "term", cmd, "string");
          break;
        case C.ConditionalBranch:
          if (cmd.parameters[0] === 5 && cmd.parameters[2] === 1) {
            add(key, "name", cmd, "string");
            warnings.add("Actor names are compared in event conditions. Keep matching names identical.");
          }
          break;
        case C.ShowChoice:
          if (choices.has(cmd.indent)) throw Error("Missing LCF choice terminator");
          choices.set(cmd.indent, {start: cmd, options: []});
          break;
        case C.ShowChoiceOption:
          if (cmd.parameters[0] >= 4) break;  // Cancel branch.
          if (!choices.has(cmd.indent)) throw Error("Orphan LCF choice");
          choices.get(cmd.indent).options.push(cmd);
          add(key, "choice", cmd, "string");
          break;
        case C.ShowChoiceEnd: {
          const group = choices.get(cmd.indent);
          if (!group) throw Error("Unmatched LCF choice terminator");
          choices.delete(cmd.indent);
          const {start, options} = group;
          const sep = ["/", ", ", ","].find(s => options.map(o => o.string).join(s) === start.string);
          if (sep) summaries.push(() => {start.string = options.map(o => o.string).join(sep);});
          else if (start.string) warnings.add("Nonstandard choice summaries were preserved. Review choice labels.");
          break;
        }
        default:
          if (cmd.code === 3007 || (cmd.string && cmd.code >= 30000))
            warnings.add("Custom event text is outside the supported LCF command set.");
      }
    }
    if (choices.size) throw Error("Unclosed LCF choice");
  }

  function pages(group, records) {
    for (const record of records) for (const page of record.pages)
      commands(group + "/" + record.id + "/pages/" + page.id, page.eventCommands);
  }

  if (format === "ldb") {
    for (const [group, properties] of Object.entries(fields))
      for (const record of data[group])
        for (const [property, kind] of Object.entries(properties))
          add(group + "/" + record.id + "/" + property, kind, record, property);
    for (const [key, text] of Object.entries(data.terms)) {
      // rpgrt synthesizes this marker for absent EasyRPG override fields.
      if (key.startsWith("easyrpg") && text === "default_term") continue;
      add("terms/" + key, "menu", data.terms, key);
    }
    for (const cmd of data.battlecommands.commands)
      add("battlecommands/" + cmd.id + "/name", "menu", cmd, "name");
    for (const event of data.commonevents)
      commands("commonevents/" + event.id, event.eventCommands);
    pages("troops", data.troops);
    if (data.maniacStringVariables.length) warnings.add("Maniac string variables were preserved without translation.");
  } else if (format === "lmu") {
    pages("events", data.events);
  } else {
    for (const map of data.maps)
      if (map.type === TreeMapMapType.map) add("maps/" + map.id + "/name", "term", map, "name");
  }
  return {slots, summaries};
}

function hasUnknown(value) {
  if (!value || typeof value !== "object" || ArrayBuffer.isView(value)) return false;
  if (Array.isArray(value)) {
    // Skip long primitive arrays such as the tile layers.
    return typeof value[0] === "object" && value.some(hasUnknown);
  }
  return Boolean(value._unknown?.length) || Object.values(value).some(hasUnknown);
}

function handle({format, engine, bytes, edits}) {
  const [decode, encode] = codecs[format];
  const input = Buffer.from(bytes, "base64");
  const options = {engine};
  const data = decode(input, options);
  if (!input.equals(encode(data, options))) {
    if (edits) throw Error("LCF cannot round-trip byte for byte");
    return {rows: [], warnings: ["Noncanonical LCF was preserved without translation because re-encoding changed bytes."]};
  }
  const warnings = new Set();
  const {slots, summaries} = collect(format, data, warnings);
  if (!edits) {
    if (hasUnknown(data)) warnings.add("Unknown LCF chunks were preserved without translation.");
    return {rows: Array.from(slots, ([key, {kind, text}]) => [key, kind, text]), warnings: [...warnings]};
  }
  for (const [key, value] of Object.entries(edits)) {
    const slot = slots.get(key);
    if (!slot || !value || value.length > 65536) throw Error("Invalid LCF replacement");
    slot.set(value);
  }
  for (const update of summaries) update();
  const out = Buffer.from(encode(data, options));
  if (out.length > 32 * 1024 * 1024) throw Error("LCF output too large");
  // Check the persisted records, including all non-text fields and unknown payloads.
  const restored = decode(out, options);
  const back = collect(format, restored, warnings);
  for (const [key, value] of Object.entries(edits)) {
    if (back.slots.get(key)?.text !== value) throw Error("LCF replacement did not persist");
    back.slots.get(key).set(slots.get(key).text);
  }
  for (const update of back.summaries) update();
  if (!input.equals(encode(restored, options))) throw Error("LCF non-text data changed");
  return {bytes: out.toString("base64")};
}

const lines = createInterface({input: process.stdin, crlfDelay: Infinity});
lines.on("line", line => {
  try {
    const result = JSON.stringify(handle(JSON.parse(line)));
    if (result.length > 48 * 1024 * 1024) throw Error("LCF response too large");
    process.stdout.write(result + "\n");
  } catch (error) {
    const message = error.message.replace(/[^ -~]/g, "?").slice(0, 180);
    process.stdout.write(JSON.stringify({error: message}) + "\n");
  }
});
