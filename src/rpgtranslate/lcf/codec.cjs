// bridge.mjs
var import_node_readline = require("node:readline");

// node_modules/rpgrt/dist/errors-BGRLyBdH.mjs
var LcfError = class extends Error {
  constructor(message, context = {}) {
    const location = [context.path, context.offset === void 0 ? void 0 : `byte ${context.offset}`].filter((part) => part !== void 0).join(", ");
    super(location === "" ? message : `${message} (${location})`);
    this.name = "LcfError";
    this.rawMessage = message;
    this.path = context.path;
    this.offset = context.offset;
  }
};
function inPath(path, run) {
  try {
    return run();
  } catch (error) {
    if (error instanceof LcfError && error.path === void 0) throw new LcfError(error.rawMessage, {
      path,
      offset: error.offset
    });
    throw error;
  }
}

// node_modules/rpgrt/dist/src-BirBkNiD.mjs
var RECORD_DESCRIPTORS = {
  Parameters: { fields: [
    {
      key: "maxhp",
      liblcfName: "maxhp",
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "maxsp",
      liblcfName: "maxsp",
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "attack",
      liblcfName: "attack",
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "defense",
      liblcfName: "defense",
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "spirit",
      liblcfName: "spirit",
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "agility",
      liblcfName: "agility",
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    }
  ] },
  Equipment: { fields: [
    {
      key: "weaponId",
      liblcfName: "weapon_id",
      codec: {
        kind: "scalar",
        scalar: "int16"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "shieldId",
      liblcfName: "shield_id",
      codec: {
        kind: "scalar",
        scalar: "int16"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "armorId",
      liblcfName: "armor_id",
      codec: {
        kind: "scalar",
        scalar: "int16"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "helmetId",
      liblcfName: "helmet_id",
      codec: {
        kind: "scalar",
        scalar: "int16"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "accessoryId",
      liblcfName: "accessory_id",
      codec: {
        kind: "scalar",
        scalar: "int16"
      },
      refRecord: "Item",
      default: 0
    }
  ] },
  EventCommand: { fields: [
    {
      key: "code",
      liblcfName: "code",
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventCommandCode",
      default: 0
    },
    {
      key: "indent",
      liblcfName: "indent",
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "string",
      liblcfName: "string",
      codec: { kind: "string" }
    },
    {
      key: "parameters",
      liblcfName: "parameters",
      codec: { kind: "berIntList" }
    }
  ] },
  MoveCommand: { fields: [
    {
      key: "commandId",
      liblcfName: "command_id",
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MoveCommandCode",
      default: 0
    },
    {
      key: "parameterString",
      liblcfName: "parameter_string",
      codec: { kind: "string" }
    },
    {
      key: "parameterA",
      liblcfName: "parameter_a",
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "parameterB",
      liblcfName: "parameter_b",
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "parameterC",
      liblcfName: "parameter_c",
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  Learning: { fields: [{
    key: "level",
    liblcfName: "level",
    id: 1,
    codec: {
      kind: "scalar",
      scalar: "berInt"
    },
    default: 1
  }, {
    key: "skillId",
    liblcfName: "skill_id",
    id: 2,
    codec: {
      kind: "scalar",
      scalar: "berInt"
    },
    refRecord: "Skill",
    default: 1
  }] },
  Actor: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "title",
      liblcfName: "title",
      id: 2,
      codec: { kind: "string" }
    },
    {
      key: "characterName",
      liblcfName: "character_name",
      id: 3,
      codec: { kind: "string" }
    },
    {
      key: "characterIndex",
      liblcfName: "character_index",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "transparent",
      liblcfName: "transparent",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "initialLevel",
      liblcfName: "initial_level",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "finalLevel",
      liblcfName: "final_level",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: {
        "2k": 50,
        "2k3": 99
      }
    },
    {
      key: "criticalHit",
      liblcfName: "critical_hit",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "criticalHitChance",
      liblcfName: "critical_hit_chance",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 30
    },
    {
      key: "faceName",
      liblcfName: "face_name",
      id: 15,
      codec: { kind: "string" }
    },
    {
      key: "faceIndex",
      liblcfName: "face_index",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "twoWeapon",
      liblcfName: "two_weapon",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "lockEquipment",
      liblcfName: "lock_equipment",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "autoBattle",
      liblcfName: "auto_battle",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "superGuard",
      liblcfName: "super_guard",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parameters",
      liblcfName: "parameters",
      id: 31,
      codec: {
        kind: "rawField",
        record: "Parameters"
      },
      isPersistedIfDefault: true
    },
    {
      key: "expBase",
      liblcfName: "exp_base",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: {
        "2k": 30,
        "2k3": 300
      }
    },
    {
      key: "expInflation",
      liblcfName: "exp_inflation",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: {
        "2k": 30,
        "2k3": 300
      }
    },
    {
      key: "expCorrection",
      liblcfName: "exp_correction",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "initialEquipment",
      liblcfName: "initial_equipment",
      id: 51,
      codec: {
        kind: "rawField",
        record: "Equipment"
      },
      isPersistedIfDefault: true
    },
    {
      key: "unarmedAnimation",
      liblcfName: "unarmed_animation",
      id: 56,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 1
    },
    {
      key: "classId",
      liblcfName: "class_id",
      id: 57,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Class",
      default: 0,
      is2k3Only: true
    },
    {
      key: "battleX",
      liblcfName: "battle_x",
      id: 59,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 220,
      is2k3Only: true
    },
    {
      key: "battleY",
      liblcfName: "battle_y",
      id: 60,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 120,
      is2k3Only: true
    },
    {
      key: "battlerAnimation",
      liblcfName: "battler_animation",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "BattlerAnimation",
      default: 1,
      is2k3Only: true
    },
    {
      key: "skills",
      liblcfName: "skills",
      id: 63,
      codec: {
        kind: "array",
        record: "Learning"
      },
      isPersistedIfDefault: true
    },
    {
      key: "renameSkill",
      liblcfName: "rename_skill",
      id: 66,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "skillName",
      liblcfName: "skill_name",
      id: 67,
      codec: { kind: "string" }
    },
    {
      key: "stateRanks",
      liblcfName: "state_ranks",
      id: 72,
      sizeId: 71,
      sizeKind: "byteLength",
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "attributeRanks",
      liblcfName: "attribute_ranks",
      id: 74,
      sizeId: 73,
      sizeKind: "byteLength",
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleCommands",
      liblcfName: "battle_commands",
      id: 80,
      codec: {
        kind: "vector",
        element: "int32"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "easyrpgActorai",
      liblcfName: "easyrpg_actorai",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgPreventCritical",
      liblcfName: "easyrpg_prevent_critical",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgRaiseEvasion",
      liblcfName: "easyrpg_raise_evasion",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgImmuneToAttributeDownshifts",
      liblcfName: "easyrpg_immune_to_attribute_downshifts",
      id: 204,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgIgnoreEvasion",
      liblcfName: "easyrpg_ignore_evasion",
      id: 205,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgUnarmedHit",
      liblcfName: "easyrpg_unarmed_hit",
      id: 206,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgUnarmedStateSet",
      liblcfName: "easyrpg_unarmed_state_set",
      id: 208,
      sizeId: 207,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" }
    },
    {
      key: "easyrpgUnarmedStateChance",
      liblcfName: "easyrpg_unarmed_state_chance",
      id: 209,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgUnarmedAttributeSet",
      liblcfName: "easyrpg_unarmed_attribute_set",
      id: 211,
      sizeId: 210,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" }
    },
    {
      key: "easyrpgDualAttack",
      liblcfName: "easyrpg_dual_attack",
      id: 212,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgAttackAll",
      liblcfName: "easyrpg_attack_all",
      id: 213,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    }
  ] },
  Sound: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" },
      default: "(OFF)",
      isPersistedIfDefault: true
    },
    {
      key: "volume",
      liblcfName: "volume",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "tempo",
      liblcfName: "tempo",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "balance",
      liblcfName: "balance",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 50
    }
  ] },
  AnimationTiming: { fields: [
    {
      key: "frame",
      liblcfName: "frame",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "se",
      liblcfName: "se",
      id: 2,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "flashScope",
      liblcfName: "flash_scope",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "AnimationTimingFlashScope",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "flashRed",
      liblcfName: "flash_red",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 31
    },
    {
      key: "flashGreen",
      liblcfName: "flash_green",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 31
    },
    {
      key: "flashBlue",
      liblcfName: "flash_blue",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 31
    },
    {
      key: "flashPower",
      liblcfName: "flash_power",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 31
    },
    {
      key: "screenShake",
      liblcfName: "screen_shake",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "AnimationTimingScreenShake",
      default: 0
    }
  ] },
  AnimationCellData: { fields: [
    {
      key: "valid",
      liblcfName: "valid",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "cellId",
      liblcfName: "cell_id",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "x",
      liblcfName: "x",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "y",
      liblcfName: "y",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "zoom",
      liblcfName: "zoom",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "toneRed",
      liblcfName: "tone_red",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "toneGreen",
      liblcfName: "tone_green",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "toneBlue",
      liblcfName: "tone_blue",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "toneGray",
      liblcfName: "tone_gray",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "transparency",
      liblcfName: "transparency",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  AnimationFrame: { fields: [{
    key: "cells",
    liblcfName: "cells",
    id: 1,
    codec: {
      kind: "array",
      record: "AnimationCellData"
    },
    isPersistedIfDefault: true
  }] },
  Animation: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "animationName",
      liblcfName: "animation_name",
      id: 2,
      codec: { kind: "string" }
    },
    {
      key: "large",
      liblcfName: "large",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "timings",
      liblcfName: "timings",
      id: 6,
      codec: {
        kind: "array",
        record: "AnimationTiming"
      },
      isPersistedIfDefault: true
    },
    {
      key: "scope",
      liblcfName: "scope",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "AnimationScope",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "position",
      liblcfName: "position",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "AnimationPosition",
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "frames",
      liblcfName: "frames",
      id: 12,
      codec: {
        kind: "array",
        record: "AnimationFrame"
      },
      isPersistedIfDefault: true
    }
  ] },
  Attribute: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "type",
      liblcfName: "type",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "AttributeType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "aRate",
      liblcfName: "a_rate",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 300
    },
    {
      key: "bRate",
      liblcfName: "b_rate",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 200
    },
    {
      key: "cRate",
      liblcfName: "c_rate",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "dRate",
      liblcfName: "d_rate",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 50
    },
    {
      key: "eRate",
      liblcfName: "e_rate",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  BattleCommand: { fields: [{
    key: "name",
    liblcfName: "name",
    id: 1,
    codec: { kind: "string" },
    isPersistedIfDefault: true
  }, {
    key: "type",
    liblcfName: "type",
    id: 2,
    codec: {
      kind: "scalar",
      scalar: "berInt"
    },
    enumRef: "BattleCommandType",
    default: 0
  }] },
  BattleCommands: { fields: [
    {
      key: "placement",
      liblcfName: "placement",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattleCommandsPlacement",
      default: 0
    },
    {
      key: "deathHandlerUnused",
      liblcfName: "death_handler_unused",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "row",
      liblcfName: "row",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattleCommandsRowShown",
      default: 0
    },
    {
      key: "battleType",
      liblcfName: "battle_type",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattleCommandsBattleType",
      default: 0
    },
    {
      key: "unusedDisplayNormalParameters",
      liblcfName: "unused_display_normal_parameters",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "commands",
      liblcfName: "commands",
      id: 10,
      codec: {
        kind: "array",
        record: "BattleCommand"
      },
      isPersistedIfDefault: true
    },
    {
      key: "deathHandler",
      liblcfName: "death_handler",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "deathEvent",
      liblcfName: "death_event",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "CommonEvent",
      default: 1
    },
    {
      key: "windowSize",
      liblcfName: "window_size",
      id: 20,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattleCommandsWindowSize",
      default: 0
    },
    {
      key: "transparency",
      liblcfName: "transparency",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattleCommandsTransparency",
      default: 0
    },
    {
      key: "deathTeleport",
      liblcfName: "death_teleport",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "deathTeleportId",
      liblcfName: "death_teleport_id",
      id: 26,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "MapUnit",
      default: 1
    },
    {
      key: "deathTeleportX",
      liblcfName: "death_teleport_x",
      id: 27,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "deathTeleportY",
      liblcfName: "death_teleport_y",
      id: 28,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "deathTeleportFace",
      liblcfName: "death_teleport_face",
      id: 29,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattleCommandsFacing",
      default: 0
    },
    {
      key: "easyrpgDefaultAtbMode",
      liblcfName: "easyrpg_default_atb_mode",
      id: 200,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SaveSystemAtbMode",
      default: 0,
      is2k3Only: true
    },
    {
      key: "easyrpgEnableBattleRowCommand",
      liblcfName: "easyrpg_enable_battle_row_command",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true,
      is2k3Only: true
    },
    {
      key: "easyrpgSequentialOrder",
      liblcfName: "easyrpg_sequential_order",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgDisableRowFeature",
      liblcfName: "easyrpg_disable_row_feature",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgFixedActorFacingDirection",
      liblcfName: "easyrpg_fixed_actor_facing_direction",
      id: 204,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "easyrpgFixedEnemyFacingDirection",
      liblcfName: "easyrpg_fixed_enemy_facing_direction",
      id: 205,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    }
  ] },
  BattlerAnimation: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "speed",
      liblcfName: "speed",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattlerAnimationSpeed",
      default: 20,
      is2k3Only: true
    },
    {
      key: "poses",
      liblcfName: "poses",
      id: 10,
      codec: {
        kind: "array",
        record: "BattlerAnimationPose"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "weapons",
      liblcfName: "weapons",
      id: 11,
      codec: {
        kind: "array",
        record: "BattlerAnimationWeapon"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    }
  ] },
  BattlerAnimationItemSkill: { fields: [
    {
      key: "unknown02",
      liblcfName: "unknown02",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "type",
      liblcfName: "type",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattlerAnimationItemSkillAnimType",
      default: 0,
      is2k3Only: true
    },
    {
      key: "weaponAnimationId",
      liblcfName: "weapon_animation_id",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "BattlerAnimationWeapon",
      default: 0,
      is2k3Only: true
    },
    {
      key: "movement",
      liblcfName: "movement",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattlerAnimationItemSkillMovement",
      default: 0,
      is2k3Only: true
    },
    {
      key: "afterImage",
      liblcfName: "after_image",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattlerAnimationItemSkillAfterimage",
      default: 0,
      is2k3Only: true
    },
    {
      key: "attacks",
      liblcfName: "attacks",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "ranged",
      liblcfName: "ranged",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "rangedAnimationId",
      liblcfName: "ranged_animation_id",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "BattlerAnimationWeapon",
      default: 0,
      is2k3Only: true
    },
    {
      key: "rangedSpeed",
      liblcfName: "ranged_speed",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattlerAnimationItemSkillSpeed",
      default: 0,
      is2k3Only: true
    },
    {
      key: "battleAnimationId",
      liblcfName: "battle_animation_id",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 1,
      is2k3Only: true
    },
    {
      key: "pose",
      liblcfName: "pose",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "BattlerAnimationPose",
      default: 3,
      is2k3Only: true
    }
  ] },
  BattlerAnimationPose: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "battlerName",
      liblcfName: "battler_name",
      id: 2,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "battlerIndex",
      liblcfName: "battler_index",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "animationType",
      liblcfName: "animation_type",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "BattlerAnimationPoseAnimType",
      default: 0,
      is2k3Only: true
    },
    {
      key: "battleAnimationId",
      liblcfName: "battle_animation_id",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 1,
      is2k3Only: true
    }
  ] },
  BattlerAnimationWeapon: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "weaponName",
      liblcfName: "weapon_name",
      id: 2,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "weaponIndex",
      liblcfName: "weapon_index",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    }
  ] },
  Chipset: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "chipsetName",
      liblcfName: "chipset_name",
      id: 2,
      codec: { kind: "string" }
    },
    {
      key: "terrainData",
      liblcfName: "terrain_data",
      id: 3,
      codec: {
        kind: "vector",
        element: "int16"
      },
      default: [
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1,
        1
      ]
    },
    {
      key: "passableDataLower",
      liblcfName: "passable_data_lower",
      id: 4,
      codec: {
        kind: "vector",
        element: "uint8"
      },
      default: [
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15
      ]
    },
    {
      key: "passableDataUpper",
      liblcfName: "passable_data_upper",
      id: 5,
      codec: {
        kind: "vector",
        element: "uint8"
      },
      default: [
        31,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15,
        15
      ]
    },
    {
      key: "animationType",
      liblcfName: "animation_type",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "ChipsetAnimType",
      default: 0
    },
    {
      key: "animationSpeed",
      liblcfName: "animation_speed",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  Class: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "twoWeapon",
      liblcfName: "two_weapon",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "lockEquipment",
      liblcfName: "lock_equipment",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "autoBattle",
      liblcfName: "auto_battle",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "superGuard",
      liblcfName: "super_guard",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parameters",
      liblcfName: "parameters",
      id: 31,
      codec: {
        kind: "rawField",
        record: "Parameters"
      }
    },
    {
      key: "expBase",
      liblcfName: "exp_base",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 300
    },
    {
      key: "expInflation",
      liblcfName: "exp_inflation",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 300
    },
    {
      key: "expCorrection",
      liblcfName: "exp_correction",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "battlerAnimation",
      liblcfName: "battler_animation",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 0
    },
    {
      key: "skills",
      liblcfName: "skills",
      id: 63,
      codec: {
        kind: "array",
        record: "Learning"
      },
      isPersistedIfDefault: true
    },
    {
      key: "stateRanks",
      liblcfName: "state_ranks",
      id: 72,
      sizeId: 71,
      sizeKind: "byteLength",
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "attributeRanks",
      liblcfName: "attribute_ranks",
      id: 74,
      sizeId: 73,
      sizeKind: "byteLength",
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleCommands",
      liblcfName: "battle_commands",
      id: 80,
      codec: {
        kind: "vector",
        element: "int32"
      },
      isPersistedIfDefault: true
    }
  ] },
  CommonEvent: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "trigger",
      liblcfName: "trigger",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "CommonEventTrigger",
      default: 5,
      isPersistedIfDefault: true
    },
    {
      key: "switchFlag",
      liblcfName: "switch_flag",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "switchId",
      liblcfName: "switch_id",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "eventCommands",
      liblcfName: "event_commands",
      id: 22,
      sizeId: 21,
      sizeKind: "byteLength",
      isSizePersistedIfDefault: true,
      codec: { kind: "eventCommands" },
      isPersistedIfDefault: true
    }
  ] },
  Skill: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "description",
      liblcfName: "description",
      id: 2,
      codec: { kind: "string" }
    },
    {
      key: "usingMessage1",
      liblcfName: "using_message1",
      id: 3,
      codec: { kind: "string" }
    },
    {
      key: "usingMessage2",
      liblcfName: "using_message2",
      id: 4,
      codec: { kind: "string" }
    },
    {
      key: "failureMessage",
      liblcfName: "failure_message",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "type",
      liblcfName: "type",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SkillType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "spType",
      liblcfName: "sp_type",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SkillSpType",
      default: 0,
      is2k3Only: true
    },
    {
      key: "spPercent",
      liblcfName: "sp_percent",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "spCost",
      liblcfName: "sp_cost",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "scope",
      liblcfName: "scope",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SkillScope",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "switchId",
      liblcfName: "switch_id",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "animationId",
      liblcfName: "animation_id",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 1
    },
    {
      key: "soundEffect",
      liblcfName: "sound_effect",
      id: 16,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "occasionField",
      liblcfName: "occasion_field",
      id: 18,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "occasionBattle",
      liblcfName: "occasion_battle",
      id: 19,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "reverseStateEffect",
      liblcfName: "reverse_state_effect",
      id: 20,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "physicalRate",
      liblcfName: "physical_rate",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "magicalRate",
      liblcfName: "magical_rate",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 3
    },
    {
      key: "variance",
      liblcfName: "variance",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4
    },
    {
      key: "power",
      liblcfName: "power",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "hit",
      liblcfName: "hit",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "affectHp",
      liblcfName: "affect_hp",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectSp",
      liblcfName: "affect_sp",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectAttack",
      liblcfName: "affect_attack",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectDefense",
      liblcfName: "affect_defense",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectSpirit",
      liblcfName: "affect_spirit",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectAgility",
      liblcfName: "affect_agility",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "absorbDamage",
      liblcfName: "absorb_damage",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "ignoreDefense",
      liblcfName: "ignore_defense",
      id: 38,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "stateEffects",
      liblcfName: "state_effects",
      id: 42,
      sizeId: 41,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" },
      isPersistedIfDefault: true
    },
    {
      key: "attributeEffects",
      liblcfName: "attribute_effects",
      id: 44,
      sizeId: 43,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" },
      isPersistedIfDefault: true
    },
    {
      key: "affectAttrDefence",
      liblcfName: "affect_attr_defence",
      id: 45,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "battlerAnimation",
      liblcfName: "battler_animation",
      id: 49,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: -1,
      is2k3Only: true
    },
    {
      key: "battlerAnimationData",
      liblcfName: "battler_animation_data",
      id: 50,
      codec: {
        kind: "array",
        record: "BattlerAnimationItemSkill"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Message",
      liblcfName: "easyrpg_battle2k3_message",
      id: 201,
      codec: { kind: "string" },
      default: "default_message",
      is2k3Only: true
    },
    {
      key: "easyrpgIgnoreReflect",
      liblcfName: "easyrpg_ignore_reflect",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgStateHit",
      liblcfName: "easyrpg_state_hit",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgAttributeHit",
      liblcfName: "easyrpg_attribute_hit",
      id: 204,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgIgnoreRestrictSkill",
      liblcfName: "easyrpg_ignore_restrict_skill",
      id: 205,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgIgnoreRestrictMagic",
      liblcfName: "easyrpg_ignore_restrict_magic",
      id: 206,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgEnableStatAbsorbing",
      liblcfName: "easyrpg_enable_stat_absorbing",
      id: 207,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgAffectedByEvadeAllPhysicalAttacks",
      liblcfName: "easyrpg_affected_by_evade_all_physical_attacks",
      id: 208,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgCriticalHitChance",
      liblcfName: "easyrpg_critical_hit_chance",
      id: 209,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgAffectedByRowModifiers",
      liblcfName: "easyrpg_affected_by_row_modifiers",
      id: 210,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgHpType",
      liblcfName: "easyrpg_hp_type",
      id: 211,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SkillSpType",
      default: 0,
      is2k3Only: true
    },
    {
      key: "easyrpgHpPercent",
      liblcfName: "easyrpg_hp_percent",
      id: 212,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "easyrpgHpCost",
      liblcfName: "easyrpg_hp_cost",
      id: 213,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  Item: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "description",
      liblcfName: "description",
      id: 2,
      codec: { kind: "string" }
    },
    {
      key: "type",
      liblcfName: "type",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "ItemType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "price",
      liblcfName: "price",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "uses",
      liblcfName: "uses",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "atkPoints1",
      liblcfName: "atk_points1",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "defPoints1",
      liblcfName: "def_points1",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "spiPoints1",
      liblcfName: "spi_points1",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "agiPoints1",
      liblcfName: "agi_points1",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "twoHanded",
      liblcfName: "two_handed",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      isPersistedIfDefault: true
    },
    {
      key: "spCost",
      liblcfName: "sp_cost",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "hit",
      liblcfName: "hit",
      id: 17,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 90
    },
    {
      key: "criticalHit",
      liblcfName: "critical_hit",
      id: 18,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "animationId",
      liblcfName: "animation_id",
      id: 20,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 1
    },
    {
      key: "preemptive",
      liblcfName: "preemptive",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "dualAttack",
      liblcfName: "dual_attack",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "attackAll",
      liblcfName: "attack_all",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "ignoreEvasion",
      liblcfName: "ignore_evasion",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "preventCritical",
      liblcfName: "prevent_critical",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "raiseEvasion",
      liblcfName: "raise_evasion",
      id: 26,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "halfSpCost",
      liblcfName: "half_sp_cost",
      id: 27,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "noTerrainDamage",
      liblcfName: "no_terrain_damage",
      id: 28,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "cursed",
      liblcfName: "cursed",
      id: 29,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "entireParty",
      liblcfName: "entire_party",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      isPersistedIfDefault: true
    },
    {
      key: "recoverHpRate",
      liblcfName: "recover_hp_rate",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "recoverHp",
      liblcfName: "recover_hp",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "recoverSpRate",
      liblcfName: "recover_sp_rate",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "recoverSp",
      liblcfName: "recover_sp",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "occasionField1",
      liblcfName: "occasion_field1",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "koOnly",
      liblcfName: "ko_only",
      id: 38,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "maxHpPoints",
      liblcfName: "max_hp_points",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maxSpPoints",
      liblcfName: "max_sp_points",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "atkPoints2",
      liblcfName: "atk_points2",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "defPoints2",
      liblcfName: "def_points2",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "spiPoints2",
      liblcfName: "spi_points2",
      id: 45,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "agiPoints2",
      liblcfName: "agi_points2",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "usingMessage",
      liblcfName: "using_message",
      id: 51,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "skillId",
      liblcfName: "skill_id",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Skill",
      default: 1
    },
    {
      key: "switchId",
      liblcfName: "switch_id",
      id: 55,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "occasionField2",
      liblcfName: "occasion_field2",
      id: 57,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "occasionBattle",
      liblcfName: "occasion_battle",
      id: 58,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "actorSet",
      liblcfName: "actor_set",
      id: 62,
      sizeId: 61,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" },
      isPersistedIfDefault: true
    },
    {
      key: "stateSet",
      liblcfName: "state_set",
      id: 64,
      sizeId: 63,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" },
      isPersistedIfDefault: true
    },
    {
      key: "attributeSet",
      liblcfName: "attribute_set",
      id: 66,
      sizeId: 65,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" },
      isPersistedIfDefault: true
    },
    {
      key: "stateChance",
      liblcfName: "state_chance",
      id: 67,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "reverseStateEffect",
      liblcfName: "reverse_state_effect",
      id: 68,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "weaponAnimation",
      liblcfName: "weapon_animation",
      id: 69,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: -1,
      is2k3Only: true
    },
    {
      key: "animationData",
      liblcfName: "animation_data",
      id: 70,
      codec: {
        kind: "array",
        record: "BattlerAnimationItemSkill"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "useSkill",
      liblcfName: "use_skill",
      id: 71,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "classSet",
      liblcfName: "class_set",
      id: 73,
      sizeId: 72,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "rangedTrajectory",
      liblcfName: "ranged_trajectory",
      id: 75,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "ItemTrajectory",
      default: 0
    },
    {
      key: "rangedTarget",
      liblcfName: "ranged_target",
      id: 76,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "ItemTarget",
      default: 0
    },
    {
      key: "easyrpgUsingMessage",
      liblcfName: "easyrpg_using_message",
      id: 201,
      codec: { kind: "string" },
      default: "default_message"
    },
    {
      key: "easyrpgMaxCount",
      liblcfName: "easyrpg_max_count",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    }
  ] },
  EnemyAction: { fields: [
    {
      key: "kind",
      liblcfName: "kind",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EnemyActionKind",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "basic",
      liblcfName: "basic",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EnemyActionBasic",
      default: 1,
      isPersistedIfDefault: true
    },
    {
      key: "skillId",
      liblcfName: "skill_id",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Skill",
      default: 1
    },
    {
      key: "enemyId",
      liblcfName: "enemy_id",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Enemy",
      default: 1
    },
    {
      key: "conditionType",
      liblcfName: "condition_type",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EnemyActionConditionType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "conditionParam1",
      liblcfName: "condition_param1",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "conditionParam2",
      liblcfName: "condition_param2",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "switchId",
      liblcfName: "switch_id",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "switchOn",
      liblcfName: "switch_on",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "switchOnId",
      liblcfName: "switch_on_id",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "switchOff",
      liblcfName: "switch_off",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "switchOffId",
      liblcfName: "switch_off_id",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "rating",
      liblcfName: "rating",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 50
    }
  ] },
  Enemy: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "battlerName",
      liblcfName: "battler_name",
      id: 2,
      codec: { kind: "string" }
    },
    {
      key: "battlerHue",
      liblcfName: "battler_hue",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maxHp",
      liblcfName: "max_hp",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10
    },
    {
      key: "maxSp",
      liblcfName: "max_sp",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10
    },
    {
      key: "attack",
      liblcfName: "attack",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10
    },
    {
      key: "defense",
      liblcfName: "defense",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10
    },
    {
      key: "spirit",
      liblcfName: "spirit",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10
    },
    {
      key: "agility",
      liblcfName: "agility",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10
    },
    {
      key: "transparent",
      liblcfName: "transparent",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "exp",
      liblcfName: "exp",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "gold",
      liblcfName: "gold",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "dropId",
      liblcfName: "drop_id",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "dropProb",
      liblcfName: "drop_prob",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "criticalHit",
      liblcfName: "critical_hit",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "criticalHitChance",
      liblcfName: "critical_hit_chance",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 30
    },
    {
      key: "miss",
      liblcfName: "miss",
      id: 26,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "levitate",
      liblcfName: "levitate",
      id: 28,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "stateRanks",
      liblcfName: "state_ranks",
      id: 32,
      sizeId: 31,
      sizeKind: "byteLength",
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "attributeRanks",
      liblcfName: "attribute_ranks",
      id: 34,
      sizeId: 33,
      sizeKind: "byteLength",
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "actions",
      liblcfName: "actions",
      id: 42,
      codec: {
        kind: "array",
        record: "EnemyAction"
      },
      isPersistedIfDefault: true
    },
    {
      key: "maniacUnarmedAnimation",
      liblcfName: "maniac_unarmed_animation",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 1
    },
    {
      key: "easyrpgEnemyai",
      liblcfName: "easyrpg_enemyai",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgPreventCritical",
      liblcfName: "easyrpg_prevent_critical",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgRaiseEvasion",
      liblcfName: "easyrpg_raise_evasion",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgImmuneToAttributeDownshifts",
      liblcfName: "easyrpg_immune_to_attribute_downshifts",
      id: 204,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgIgnoreEvasion",
      liblcfName: "easyrpg_ignore_evasion",
      id: 205,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgHit",
      liblcfName: "easyrpg_hit",
      id: 206,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgStateSet",
      liblcfName: "easyrpg_state_set",
      id: 208,
      sizeId: 207,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" }
    },
    {
      key: "easyrpgStateChance",
      liblcfName: "easyrpg_state_chance",
      id: 209,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgAttributeSet",
      liblcfName: "easyrpg_attribute_set",
      id: 211,
      sizeId: 210,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" }
    },
    {
      key: "easyrpgSuperGuard",
      liblcfName: "easyrpg_super_guard",
      id: 212,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgAttackAll",
      liblcfName: "easyrpg_attack_all",
      id: 213,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    }
  ] },
  TroopMember: { fields: [
    {
      key: "enemyId",
      liblcfName: "enemy_id",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Enemy",
      default: 1
    },
    {
      key: "x",
      liblcfName: "x",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "y",
      liblcfName: "y",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "invisible",
      liblcfName: "invisible",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    }
  ] },
  TroopPageCondition: { fields: [
    {
      key: "flags",
      liblcfName: "flags",
      id: 1,
      codec: {
        kind: "flags",
        flagSet: "TroopPageCondition"
      },
      isPersistedIfDefault: true
    },
    {
      key: "switchAId",
      liblcfName: "switch_a_id",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "switchBId",
      liblcfName: "switch_b_id",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "variableId",
      liblcfName: "variable_id",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Variable",
      default: 1
    },
    {
      key: "variableValue",
      liblcfName: "variable_value",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "turnA",
      liblcfName: "turn_a",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "turnB",
      liblcfName: "turn_b",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "fatigueMin",
      liblcfName: "fatigue_min",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "fatigueMax",
      liblcfName: "fatigue_max",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "enemyId",
      liblcfName: "enemy_id",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "enemyHpMin",
      liblcfName: "enemy_hp_min",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "enemyHpMax",
      liblcfName: "enemy_hp_max",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "actorId",
      liblcfName: "actor_id",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: 1
    },
    {
      key: "actorHpMin",
      liblcfName: "actor_hp_min",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "actorHpMax",
      liblcfName: "actor_hp_max",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "turnEnemyId",
      liblcfName: "turn_enemy_id",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "turnEnemyA",
      liblcfName: "turn_enemy_a",
      id: 17,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "turnEnemyB",
      liblcfName: "turn_enemy_b",
      id: 18,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "turnActorId",
      liblcfName: "turn_actor_id",
      id: 19,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: 1,
      is2k3Only: true
    },
    {
      key: "turnActorA",
      liblcfName: "turn_actor_a",
      id: 20,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "turnActorB",
      liblcfName: "turn_actor_b",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "commandActorId",
      liblcfName: "command_actor_id",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: 1,
      is2k3Only: true
    },
    {
      key: "commandId",
      liblcfName: "command_id",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "BattleCommand",
      default: 1,
      is2k3Only: true
    }
  ] },
  TroopPage: { fields: [{
    key: "condition",
    liblcfName: "condition",
    id: 2,
    codec: {
      kind: "record",
      record: "TroopPageCondition"
    },
    isPersistedIfDefault: true
  }, {
    key: "eventCommands",
    liblcfName: "event_commands",
    id: 12,
    sizeId: 11,
    sizeKind: "byteLength",
    isSizePersistedIfDefault: true,
    codec: { kind: "eventCommands" },
    isPersistedIfDefault: true
  }] },
  Troop: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "members",
      liblcfName: "members",
      id: 2,
      codec: {
        kind: "array",
        record: "TroopMember"
      },
      isPersistedIfDefault: true
    },
    {
      key: "autoAlignment",
      liblcfName: "auto_alignment",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "terrainSet",
      liblcfName: "terrain_set",
      id: 5,
      sizeId: 4,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" },
      isPersistedIfDefault: true
    },
    {
      key: "appearRandomly",
      liblcfName: "appear_randomly",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "pages",
      liblcfName: "pages",
      id: 11,
      codec: {
        kind: "array",
        record: "TroopPage"
      },
      isPersistedIfDefault: true
    }
  ] },
  Terrain: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "damage",
      liblcfName: "damage",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "encounterRate",
      liblcfName: "encounter_rate",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "backgroundName",
      liblcfName: "background_name",
      id: 4,
      codec: { kind: "string" }
    },
    {
      key: "boatPass",
      liblcfName: "boat_pass",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "shipPass",
      liblcfName: "ship_pass",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "airshipPass",
      liblcfName: "airship_pass",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "airshipLand",
      liblcfName: "airship_land",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "bushDepth",
      liblcfName: "bush_depth",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "TerrainBushDepth",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "footstep",
      liblcfName: "footstep",
      id: 15,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "onDamageSe",
      liblcfName: "on_damage_se",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "backgroundType",
      liblcfName: "background_type",
      id: 17,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "TerrainBGAssociation",
      default: 0,
      is2k3Only: true
    },
    {
      key: "backgroundAName",
      liblcfName: "background_a_name",
      id: 21,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "backgroundAScrollh",
      liblcfName: "background_a_scrollh",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "backgroundAScrollv",
      liblcfName: "background_a_scrollv",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "backgroundAScrollhSpeed",
      liblcfName: "background_a_scrollh_speed",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "backgroundAScrollvSpeed",
      liblcfName: "background_a_scrollv_speed",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "backgroundB",
      liblcfName: "background_b",
      id: 30,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "backgroundBName",
      liblcfName: "background_b_name",
      id: 31,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "backgroundBScrollh",
      liblcfName: "background_b_scrollh",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "backgroundBScrollv",
      liblcfName: "background_b_scrollv",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "backgroundBScrollhSpeed",
      liblcfName: "background_b_scrollh_speed",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "backgroundBScrollvSpeed",
      liblcfName: "background_b_scrollv_speed",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "specialFlags",
      liblcfName: "special_flags",
      id: 40,
      codec: {
        kind: "flags",
        flagSet: "Terrain"
      },
      is2k3Only: true
    },
    {
      key: "specialBackParty",
      liblcfName: "special_back_party",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 15,
      is2k3Only: true
    },
    {
      key: "specialBackEnemies",
      liblcfName: "special_back_enemies",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10,
      is2k3Only: true
    },
    {
      key: "specialLateralParty",
      liblcfName: "special_lateral_party",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 10,
      is2k3Only: true
    },
    {
      key: "specialLateralEnemies",
      liblcfName: "special_lateral_enemies",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 5,
      is2k3Only: true
    },
    {
      key: "gridLocation",
      liblcfName: "grid_location",
      id: 45,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "gridTopY",
      liblcfName: "grid_top_y",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 120,
      is2k3Only: true
    },
    {
      key: "gridElongation",
      liblcfName: "grid_elongation",
      id: 47,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 392,
      is2k3Only: true
    },
    {
      key: "gridInclination",
      liblcfName: "grid_inclination",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 16e3,
      is2k3Only: true
    },
    {
      key: "easyrpgDamageInPercent",
      liblcfName: "easyrpg_damage_in_percent",
      id: 200,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgDamageCanKill",
      liblcfName: "easyrpg_damage_can_kill",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    }
  ] },
  State: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "type",
      liblcfName: "type",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "StatePersistence",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "color",
      liblcfName: "color",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 6
    },
    {
      key: "priority",
      liblcfName: "priority",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 50
    },
    {
      key: "restriction",
      liblcfName: "restriction",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "StateRestriction",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "aRate",
      liblcfName: "a_rate",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "bRate",
      liblcfName: "b_rate",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 80
    },
    {
      key: "cRate",
      liblcfName: "c_rate",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 60
    },
    {
      key: "dRate",
      liblcfName: "d_rate",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 30
    },
    {
      key: "eRate",
      liblcfName: "e_rate",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "holdTurn",
      liblcfName: "hold_turn",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "autoReleaseProb",
      liblcfName: "auto_release_prob",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "releaseByDamage",
      liblcfName: "release_by_damage",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "affectType",
      liblcfName: "affect_type",
      id: 30,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "StateAffectType",
      default: 0,
      is2k3Only: true
    },
    {
      key: "affectAttack",
      liblcfName: "affect_attack",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectDefense",
      liblcfName: "affect_defense",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectSpirit",
      liblcfName: "affect_spirit",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "affectAgility",
      liblcfName: "affect_agility",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "reduceHitRatio",
      liblcfName: "reduce_hit_ratio",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "avoidAttacks",
      liblcfName: "avoid_attacks",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "reflectMagic",
      liblcfName: "reflect_magic",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "cursed",
      liblcfName: "cursed",
      id: 38,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "battlerAnimationId",
      liblcfName: "battler_animation_id",
      id: 39,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Animation",
      default: 100,
      is2k3Only: true
    },
    {
      key: "restrictSkill",
      liblcfName: "restrict_skill",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "restrictSkillLevel",
      liblcfName: "restrict_skill_level",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "restrictMagic",
      liblcfName: "restrict_magic",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "restrictMagicLevel",
      liblcfName: "restrict_magic_level",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "hpChangeType",
      liblcfName: "hp_change_type",
      id: 45,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "StateChangeType",
      default: 0
    },
    {
      key: "spChangeType",
      liblcfName: "sp_change_type",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "StateChangeType",
      default: 0
    },
    {
      key: "messageActor",
      liblcfName: "message_actor",
      id: 51,
      codec: { kind: "string" }
    },
    {
      key: "messageEnemy",
      liblcfName: "message_enemy",
      id: 52,
      codec: { kind: "string" }
    },
    {
      key: "messageAlready",
      liblcfName: "message_already",
      id: 53,
      codec: { kind: "string" }
    },
    {
      key: "messageAffected",
      liblcfName: "message_affected",
      id: 54,
      codec: { kind: "string" }
    },
    {
      key: "messageRecovery",
      liblcfName: "message_recovery",
      id: 55,
      codec: { kind: "string" }
    },
    {
      key: "hpChangeMax",
      liblcfName: "hp_change_max",
      id: 61,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "hpChangeVal",
      liblcfName: "hp_change_val",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "hpChangeMapSteps",
      liblcfName: "hp_change_map_steps",
      id: 63,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "hpChangeMapVal",
      liblcfName: "hp_change_map_val",
      id: 64,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "spChangeMax",
      liblcfName: "sp_change_max",
      id: 65,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "spChangeVal",
      liblcfName: "sp_change_val",
      id: 66,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "spChangeMapSteps",
      liblcfName: "sp_change_map_steps",
      id: 67,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "spChangeMapVal",
      liblcfName: "sp_change_map_val",
      id: 68,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgImmuneStates",
      liblcfName: "easyrpg_immune_states",
      id: 201,
      sizeId: 200,
      sizeKind: "byteLength",
      codec: { kind: "dbBitArray" }
    }
  ] },
  Terms: { fields: [
    {
      key: "encounter",
      liblcfName: "encounter",
      id: 1,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "specialCombat",
      liblcfName: "special_combat",
      id: 2,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "escapeSuccess",
      liblcfName: "escape_success",
      id: 3,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "escapeFailure",
      liblcfName: "escape_failure",
      id: 4,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "victory",
      liblcfName: "victory",
      id: 5,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "defeat",
      liblcfName: "defeat",
      id: 6,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "expReceived",
      liblcfName: "exp_received",
      id: 7,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "goldRecievedA",
      liblcfName: "gold_recieved_a",
      id: 8,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "goldRecievedB",
      liblcfName: "gold_recieved_b",
      id: 9,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "itemRecieved",
      liblcfName: "item_recieved",
      id: 10,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "attacking",
      liblcfName: "attacking",
      id: 11,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "enemyCritical",
      liblcfName: "enemy_critical",
      id: 12,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "actorCritical",
      liblcfName: "actor_critical",
      id: 13,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "defending",
      liblcfName: "defending",
      id: 14,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "observing",
      liblcfName: "observing",
      id: 15,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "focus",
      liblcfName: "focus",
      id: 16,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "autodestruction",
      liblcfName: "autodestruction",
      id: 17,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "enemyEscape",
      liblcfName: "enemy_escape",
      id: 18,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "enemyTransform",
      liblcfName: "enemy_transform",
      id: 19,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "enemyDamaged",
      liblcfName: "enemy_damaged",
      id: 20,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "enemyUndamaged",
      liblcfName: "enemy_undamaged",
      id: 21,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "actorDamaged",
      liblcfName: "actor_damaged",
      id: 22,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "actorUndamaged",
      liblcfName: "actor_undamaged",
      id: 23,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "skillFailureA",
      liblcfName: "skill_failure_a",
      id: 24,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "skillFailureB",
      liblcfName: "skill_failure_b",
      id: 25,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "skillFailureC",
      liblcfName: "skill_failure_c",
      id: 26,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "dodge",
      liblcfName: "dodge",
      id: 27,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "useItem",
      liblcfName: "use_item",
      id: 28,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "hpRecovery",
      liblcfName: "hp_recovery",
      id: 29,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "parameterIncrease",
      liblcfName: "parameter_increase",
      id: 30,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "parameterDecrease",
      liblcfName: "parameter_decrease",
      id: 31,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "enemyHpAbsorbed",
      liblcfName: "enemy_hp_absorbed",
      id: 32,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "actorHpAbsorbed",
      liblcfName: "actor_hp_absorbed",
      id: 33,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "resistanceIncrease",
      liblcfName: "resistance_increase",
      id: 34,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "resistanceDecrease",
      liblcfName: "resistance_decrease",
      id: 35,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "levelUp",
      liblcfName: "level_up",
      id: 36,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "skillLearned",
      liblcfName: "skill_learned",
      id: 37,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "battleStart",
      liblcfName: "battle_start",
      id: 38,
      codec: { kind: "string" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "miss",
      liblcfName: "miss",
      id: 39,
      codec: { kind: "string" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "shopGreeting1",
      liblcfName: "shop_greeting1",
      id: 41,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopRegreeting1",
      liblcfName: "shop_regreeting1",
      id: 42,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuy1",
      liblcfName: "shop_buy1",
      id: 43,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSell1",
      liblcfName: "shop_sell1",
      id: 44,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopLeave1",
      liblcfName: "shop_leave1",
      id: 45,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuySelect1",
      liblcfName: "shop_buy_select1",
      id: 46,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuyNumber1",
      liblcfName: "shop_buy_number1",
      id: 47,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopPurchased1",
      liblcfName: "shop_purchased1",
      id: 48,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSellSelect1",
      liblcfName: "shop_sell_select1",
      id: 49,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSellNumber1",
      liblcfName: "shop_sell_number1",
      id: 50,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSold1",
      liblcfName: "shop_sold1",
      id: 51,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopGreeting2",
      liblcfName: "shop_greeting2",
      id: 54,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopRegreeting2",
      liblcfName: "shop_regreeting2",
      id: 55,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuy2",
      liblcfName: "shop_buy2",
      id: 56,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSell2",
      liblcfName: "shop_sell2",
      id: 57,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopLeave2",
      liblcfName: "shop_leave2",
      id: 58,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuySelect2",
      liblcfName: "shop_buy_select2",
      id: 59,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuyNumber2",
      liblcfName: "shop_buy_number2",
      id: 60,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopPurchased2",
      liblcfName: "shop_purchased2",
      id: 61,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSellSelect2",
      liblcfName: "shop_sell_select2",
      id: 62,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSellNumber2",
      liblcfName: "shop_sell_number2",
      id: 63,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSold2",
      liblcfName: "shop_sold2",
      id: 64,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopGreeting3",
      liblcfName: "shop_greeting3",
      id: 67,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopRegreeting3",
      liblcfName: "shop_regreeting3",
      id: 68,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuy3",
      liblcfName: "shop_buy3",
      id: 69,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSell3",
      liblcfName: "shop_sell3",
      id: 70,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopLeave3",
      liblcfName: "shop_leave3",
      id: 71,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuySelect3",
      liblcfName: "shop_buy_select3",
      id: 72,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopBuyNumber3",
      liblcfName: "shop_buy_number3",
      id: 73,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopPurchased3",
      liblcfName: "shop_purchased3",
      id: 74,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSellSelect3",
      liblcfName: "shop_sell_select3",
      id: 75,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSellNumber3",
      liblcfName: "shop_sell_number3",
      id: 76,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shopSold3",
      liblcfName: "shop_sold3",
      id: 77,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innAGreeting1",
      liblcfName: "inn_a_greeting_1",
      id: 80,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innAGreeting2",
      liblcfName: "inn_a_greeting_2",
      id: 81,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innAGreeting3",
      liblcfName: "inn_a_greeting_3",
      id: 82,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innAAccept",
      liblcfName: "inn_a_accept",
      id: 83,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innACancel",
      liblcfName: "inn_a_cancel",
      id: 84,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innBGreeting1",
      liblcfName: "inn_b_greeting_1",
      id: 85,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innBGreeting2",
      liblcfName: "inn_b_greeting_2",
      id: 86,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innBGreeting3",
      liblcfName: "inn_b_greeting_3",
      id: 87,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innBAccept",
      liblcfName: "inn_b_accept",
      id: 88,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "innBCancel",
      liblcfName: "inn_b_cancel",
      id: 89,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "possessedItems",
      liblcfName: "possessed_items",
      id: 92,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "equippedItems",
      liblcfName: "equipped_items",
      id: 93,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "gold",
      liblcfName: "gold",
      id: 95,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "battleFight",
      liblcfName: "battle_fight",
      id: 101,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "battleAuto",
      liblcfName: "battle_auto",
      id: 102,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "battleEscape",
      liblcfName: "battle_escape",
      id: 103,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "commandAttack",
      liblcfName: "command_attack",
      id: 104,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "commandDefend",
      liblcfName: "command_defend",
      id: 105,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "commandItem",
      liblcfName: "command_item",
      id: 106,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "commandSkill",
      liblcfName: "command_skill",
      id: 107,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "menuEquipment",
      liblcfName: "menu_equipment",
      id: 108,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "menuSave",
      liblcfName: "menu_save",
      id: 110,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "menuQuit",
      liblcfName: "menu_quit",
      id: 112,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "newGame",
      liblcfName: "new_game",
      id: 114,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "loadGame",
      liblcfName: "load_game",
      id: 115,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "exitGame",
      liblcfName: "exit_game",
      id: 117,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "status",
      liblcfName: "status",
      id: 118,
      codec: { kind: "string" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "row",
      liblcfName: "row",
      id: 119,
      codec: { kind: "string" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "order",
      liblcfName: "order",
      id: 120,
      codec: { kind: "string" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "waitOn",
      liblcfName: "wait_on",
      id: 121,
      codec: { kind: "string" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "waitOff",
      liblcfName: "wait_off",
      id: 122,
      codec: { kind: "string" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "level",
      liblcfName: "level",
      id: 123,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "healthPoints",
      liblcfName: "health_points",
      id: 124,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "spiritPoints",
      liblcfName: "spirit_points",
      id: 125,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "normalStatus",
      liblcfName: "normal_status",
      id: 126,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "expShort",
      liblcfName: "exp_short",
      id: 127,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "lvlShort",
      liblcfName: "lvl_short",
      id: 128,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "hpShort",
      liblcfName: "hp_short",
      id: 129,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "spShort",
      liblcfName: "sp_short",
      id: 130,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "spCost",
      liblcfName: "sp_cost",
      id: 131,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "attack",
      liblcfName: "attack",
      id: 132,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "defense",
      liblcfName: "defense",
      id: 133,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "spirit",
      liblcfName: "spirit",
      id: 134,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "agility",
      liblcfName: "agility",
      id: 135,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "weapon",
      liblcfName: "weapon",
      id: 136,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "shield",
      liblcfName: "shield",
      id: 137,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "armor",
      liblcfName: "armor",
      id: 138,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "helmet",
      liblcfName: "helmet",
      id: 139,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "accessory",
      liblcfName: "accessory",
      id: 140,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "saveGameMessage",
      liblcfName: "save_game_message",
      id: 146,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "loadGameMessage",
      liblcfName: "load_game_message",
      id: 147,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "file",
      liblcfName: "file",
      id: 148,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "exitGameMessage",
      liblcfName: "exit_game_message",
      id: 151,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "yes",
      liblcfName: "yes",
      id: 152,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "no",
      liblcfName: "no",
      id: 153,
      codec: { kind: "string" },
      isPersistedIfDefault: true
    },
    {
      key: "maniacItemReceivedA",
      liblcfName: "maniac_item_received_a",
      id: 161,
      codec: { kind: "string" }
    },
    {
      key: "maniacLevelUpA",
      liblcfName: "maniac_level_up_a",
      id: 162,
      codec: { kind: "string" }
    },
    {
      key: "maniacLevelUpB",
      liblcfName: "maniac_level_up_b",
      id: 163,
      codec: { kind: "string" }
    },
    {
      key: "maniacLevelUpC",
      liblcfName: "maniac_level_up_c",
      id: 164,
      codec: { kind: "string" }
    },
    {
      key: "maniacExpReceivedA",
      liblcfName: "maniac_exp_received_a",
      id: 165,
      codec: { kind: "string" }
    },
    {
      key: "maniacSkillLearnedA",
      liblcfName: "maniac_skill_learned_a",
      id: 166,
      codec: { kind: "string" }
    },
    {
      key: "easyrpgItemNumberSeparator",
      liblcfName: "easyrpg_item_number_separator",
      id: 200,
      codec: { kind: "string" },
      default: "default_term"
    },
    {
      key: "easyrpgSkillCostSeparator",
      liblcfName: "easyrpg_skill_cost_separator",
      id: 201,
      codec: { kind: "string" },
      default: "default_term"
    },
    {
      key: "easyrpgEquipmentArrow",
      liblcfName: "easyrpg_equipment_arrow",
      id: 202,
      codec: { kind: "string" },
      default: "default_term"
    },
    {
      key: "easyrpgStatusSceneName",
      liblcfName: "easyrpg_status_scene_name",
      id: 203,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgStatusSceneClass",
      liblcfName: "easyrpg_status_scene_class",
      id: 204,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgStatusSceneTitle",
      liblcfName: "easyrpg_status_scene_title",
      id: 205,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgStatusSceneCondition",
      liblcfName: "easyrpg_status_scene_condition",
      id: 206,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgStatusSceneFront",
      liblcfName: "easyrpg_status_scene_front",
      id: 207,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgStatusSceneBack",
      liblcfName: "easyrpg_status_scene_back",
      id: 208,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgOrderSceneConfirm",
      liblcfName: "easyrpg_order_scene_confirm",
      id: 209,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgOrderSceneRedo",
      liblcfName: "easyrpg_order_scene_redo",
      id: 210,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3DoubleAttack",
      liblcfName: "easyrpg_battle2k3_double_attack",
      id: 211,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Defend",
      liblcfName: "easyrpg_battle2k3_defend",
      id: 212,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Observe",
      liblcfName: "easyrpg_battle2k3_observe",
      id: 213,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Charge",
      liblcfName: "easyrpg_battle2k3_charge",
      id: 214,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Selfdestruct",
      liblcfName: "easyrpg_battle2k3_selfdestruct",
      id: 215,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Escape",
      liblcfName: "easyrpg_battle2k3_escape",
      id: 216,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3SpecialCombatBack",
      liblcfName: "easyrpg_battle2k3_special_combat_back",
      id: 217,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Skill",
      liblcfName: "easyrpg_battle2k3_skill",
      id: 218,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    },
    {
      key: "easyrpgBattle2k3Item",
      liblcfName: "easyrpg_battle2k3_item",
      id: 219,
      codec: { kind: "string" },
      default: "default_term",
      is2k3Only: true
    }
  ] },
  Music: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" },
      default: "(OFF)",
      isPersistedIfDefault: true
    },
    {
      key: "fadein",
      liblcfName: "fadein",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "volume",
      liblcfName: "volume",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "tempo",
      liblcfName: "tempo",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "balance",
      liblcfName: "balance",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 50
    }
  ] },
  TestBattler: { fields: [
    {
      key: "actorId",
      liblcfName: "actor_id",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: 1
    },
    {
      key: "level",
      liblcfName: "level",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "weaponId",
      liblcfName: "weapon_id",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "shieldId",
      liblcfName: "shield_id",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "armorId",
      liblcfName: "armor_id",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "helmetId",
      liblcfName: "helmet_id",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Item",
      default: 0
    },
    {
      key: "accessoryId",
      liblcfName: "accessory_id",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Item",
      default: 0
    }
  ] },
  System: { fields: [
    {
      key: "ldbId",
      liblcfName: "ldb_id",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "boatName",
      liblcfName: "boat_name",
      id: 11,
      codec: { kind: "string" }
    },
    {
      key: "shipName",
      liblcfName: "ship_name",
      id: 12,
      codec: { kind: "string" }
    },
    {
      key: "airshipName",
      liblcfName: "airship_name",
      id: 13,
      codec: { kind: "string" }
    },
    {
      key: "boatIndex",
      liblcfName: "boat_index",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shipIndex",
      liblcfName: "ship_index",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "airshipIndex",
      liblcfName: "airship_index",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "titleName",
      liblcfName: "title_name",
      id: 17,
      codec: { kind: "string" }
    },
    {
      key: "gameoverName",
      liblcfName: "gameover_name",
      id: 18,
      codec: { kind: "string" }
    },
    {
      key: "systemName",
      liblcfName: "system_name",
      id: 19,
      codec: { kind: "string" }
    },
    {
      key: "system2Name",
      liblcfName: "system2_name",
      id: 20,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "party",
      liblcfName: "party",
      id: 22,
      sizeId: 21,
      sizeKind: "elementCount",
      codec: {
        kind: "vector",
        element: "int16"
      },
      default: [1],
      isPersistedIfDefault: true
    },
    {
      key: "menuCommands",
      liblcfName: "menu_commands",
      id: 27,
      sizeId: 26,
      sizeKind: "elementCount",
      codec: {
        kind: "vector",
        element: "int16"
      },
      default: [1],
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "titleMusic",
      liblcfName: "title_music",
      id: 31,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleMusic",
      liblcfName: "battle_music",
      id: 32,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleEndMusic",
      liblcfName: "battle_end_music",
      id: 33,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "innMusic",
      liblcfName: "inn_music",
      id: 34,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "boatMusic",
      liblcfName: "boat_music",
      id: 35,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "shipMusic",
      liblcfName: "ship_music",
      id: 36,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "airshipMusic",
      liblcfName: "airship_music",
      id: 37,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "gameoverMusic",
      liblcfName: "gameover_music",
      id: 38,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "cursorSe",
      liblcfName: "cursor_se",
      id: 41,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "decisionSe",
      liblcfName: "decision_se",
      id: 42,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "cancelSe",
      liblcfName: "cancel_se",
      id: 43,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "buzzerSe",
      liblcfName: "buzzer_se",
      id: 44,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleSe",
      liblcfName: "battle_se",
      id: 45,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "escapeSe",
      liblcfName: "escape_se",
      id: 46,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "enemyAttackSe",
      liblcfName: "enemy_attack_se",
      id: 47,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "enemyDamagedSe",
      liblcfName: "enemy_damaged_se",
      id: 48,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "actorDamagedSe",
      liblcfName: "actor_damaged_se",
      id: 49,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "dodgeSe",
      liblcfName: "dodge_se",
      id: 50,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "enemyDeathSe",
      liblcfName: "enemy_death_se",
      id: 51,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "itemSe",
      liblcfName: "item_se",
      id: 52,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "transitionOut",
      liblcfName: "transition_out",
      id: 61,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFadeOut",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "transitionIn",
      liblcfName: "transition_in",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFadeIn",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "battleStartFadeout",
      liblcfName: "battle_start_fadeout",
      id: 63,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFadeOut",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "battleStartFadein",
      liblcfName: "battle_start_fadein",
      id: 64,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFadeIn",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "battleEndFadeout",
      liblcfName: "battle_end_fadeout",
      id: 65,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFadeOut",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "battleEndFadein",
      liblcfName: "battle_end_fadein",
      id: 66,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFadeIn",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "messageStretch",
      liblcfName: "message_stretch",
      id: 71,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemStretch",
      default: 0
    },
    {
      key: "fontId",
      liblcfName: "font_id",
      id: 72,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFont",
      default: 0
    },
    {
      key: "selectedCondition",
      liblcfName: "selected_condition",
      id: 81,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "selectedHero",
      liblcfName: "selected_hero",
      id: 82,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "battletestBackground",
      liblcfName: "battletest_background",
      id: 84,
      codec: { kind: "string" }
    },
    {
      key: "battletestData",
      liblcfName: "battletest_data",
      id: 85,
      codec: {
        kind: "array",
        record: "TestBattler"
      },
      isPersistedIfDefault: true
    },
    {
      key: "saveCount",
      liblcfName: "save_count",
      id: 91,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "battletestTerrain",
      liblcfName: "battletest_terrain",
      id: 94,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Terrain",
      default: 0
    },
    {
      key: "battletestFormation",
      liblcfName: "battletest_formation",
      id: 95,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemBattleFormation",
      default: 0
    },
    {
      key: "battletestCondition",
      liblcfName: "battletest_condition",
      id: 96,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemBattleCondition",
      default: 0
    },
    {
      key: "equipmentSetting",
      liblcfName: "equipment_setting",
      id: 97,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemEquipmentSetting",
      default: 0,
      is2k3Only: true
    },
    {
      key: "battletestAltTerrain",
      liblcfName: "battletest_alt_terrain",
      id: 98,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Terrain",
      default: -1,
      is2k3Only: true
    },
    {
      key: "showFrame",
      liblcfName: "show_frame",
      id: 99,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "frameName",
      liblcfName: "frame_name",
      id: 100,
      codec: { kind: "string" },
      is2k3Only: true
    },
    {
      key: "invertAnimations",
      liblcfName: "invert_animations",
      id: 101,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "showTitle",
      liblcfName: "show_title",
      id: 111,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true,
      is2k3Only: true
    },
    {
      key: "easyrpgAlternativeExp",
      liblcfName: "easyrpg_alternative_exp",
      id: 200,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgBattleOptions",
      liblcfName: "easyrpg_battle_options",
      id: 201,
      codec: {
        kind: "vector",
        element: "int16"
      },
      default: [
        0,
        1,
        2
      ]
    },
    {
      key: "easyrpgMaxActorHp",
      liblcfName: "easyrpg_max_actor_hp",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxEnemyHp",
      liblcfName: "easyrpg_max_enemy_hp",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxDamage",
      liblcfName: "easyrpg_max_damage",
      id: 204,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxExp",
      liblcfName: "easyrpg_max_exp",
      id: 205,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxLevel",
      liblcfName: "easyrpg_max_level",
      id: 206,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxSavefiles",
      liblcfName: "easyrpg_max_savefiles",
      id: 207,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 15
    },
    {
      key: "easyrpgMaxItemCount",
      liblcfName: "easyrpg_max_item_count",
      id: 208,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgVariableMinValue",
      liblcfName: "easyrpg_variable_min_value",
      id: 209,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgVariableMaxValue",
      liblcfName: "easyrpg_variable_max_value",
      id: 210,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgMaxActorSp",
      liblcfName: "easyrpg_max_actor_sp",
      id: 211,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxEnemySp",
      liblcfName: "easyrpg_max_enemy_sp",
      id: 212,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxStatBaseValue",
      liblcfName: "easyrpg_max_stat_base_value",
      id: 213,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgMaxStatBattleValue",
      liblcfName: "easyrpg_max_stat_battle_value",
      id: 214,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgUseRpg2kBattleSystem",
      liblcfName: "easyrpg_use_rpg2k_battle_system",
      id: 215,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgBattleUseRpg2keStrings",
      liblcfName: "easyrpg_battle_use_rpg2ke_strings",
      id: 216,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgUseRpg2kBattleCommands",
      liblcfName: "easyrpg_use_rpg2k_battle_commands",
      id: 217,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "easyrpgDefaultActorai",
      liblcfName: "easyrpg_default_actorai",
      id: 218,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "easyrpgDefaultEnemyai",
      liblcfName: "easyrpg_default_enemyai",
      id: 219,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    }
  ] },
  Switch: { fields: [{
    key: "name",
    liblcfName: "name",
    id: 1,
    codec: { kind: "string" }
  }] },
  Variable: { fields: [{
    key: "name",
    liblcfName: "name",
    id: 1,
    codec: { kind: "string" }
  }] },
  Database: { fields: [
    {
      key: "actors",
      liblcfName: "actors",
      id: 11,
      codec: {
        kind: "array",
        record: "Actor"
      },
      isPersistedIfDefault: true
    },
    {
      key: "skills",
      liblcfName: "skills",
      id: 12,
      codec: {
        kind: "array",
        record: "Skill"
      },
      isPersistedIfDefault: true
    },
    {
      key: "items",
      liblcfName: "items",
      id: 13,
      codec: {
        kind: "array",
        record: "Item"
      },
      isPersistedIfDefault: true
    },
    {
      key: "enemies",
      liblcfName: "enemies",
      id: 14,
      codec: {
        kind: "array",
        record: "Enemy"
      },
      isPersistedIfDefault: true
    },
    {
      key: "troops",
      liblcfName: "troops",
      id: 15,
      codec: {
        kind: "array",
        record: "Troop"
      },
      isPersistedIfDefault: true
    },
    {
      key: "terrains",
      liblcfName: "terrains",
      id: 16,
      codec: {
        kind: "array",
        record: "Terrain"
      },
      isPersistedIfDefault: true
    },
    {
      key: "attributes",
      liblcfName: "attributes",
      id: 17,
      codec: {
        kind: "array",
        record: "Attribute"
      },
      isPersistedIfDefault: true
    },
    {
      key: "states",
      liblcfName: "states",
      id: 18,
      codec: {
        kind: "array",
        record: "State"
      },
      isPersistedIfDefault: true
    },
    {
      key: "animations",
      liblcfName: "animations",
      id: 19,
      codec: {
        kind: "array",
        record: "Animation"
      },
      isPersistedIfDefault: true
    },
    {
      key: "chipsets",
      liblcfName: "chipsets",
      id: 20,
      codec: {
        kind: "array",
        record: "Chipset"
      },
      isPersistedIfDefault: true
    },
    {
      key: "terms",
      liblcfName: "terms",
      id: 21,
      codec: {
        kind: "record",
        record: "Terms"
      },
      isPersistedIfDefault: true
    },
    {
      key: "system",
      liblcfName: "system",
      id: 22,
      codec: {
        kind: "record",
        record: "System"
      },
      isPersistedIfDefault: true
    },
    {
      key: "switches",
      liblcfName: "switches",
      id: 23,
      codec: {
        kind: "array",
        record: "Switch"
      },
      isPersistedIfDefault: true
    },
    {
      key: "variables",
      liblcfName: "variables",
      id: 24,
      codec: {
        kind: "array",
        record: "Variable"
      },
      isPersistedIfDefault: true
    },
    {
      key: "commonevents",
      liblcfName: "commonevents",
      id: 25,
      codec: {
        kind: "array",
        record: "CommonEvent"
      },
      isPersistedIfDefault: true
    },
    {
      key: "version",
      liblcfName: "version",
      id: 26,
      codec: { kind: "databaseVersion" },
      default: 0
    },
    {
      key: "commoneventD2",
      liblcfName: "commoneventD2",
      id: 27,
      codec: { kind: "emptyBlock" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "commoneventD3",
      liblcfName: "commoneventD3",
      id: 28,
      codec: { kind: "emptyBlock" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "battlecommands",
      liblcfName: "battlecommands",
      id: 29,
      codec: {
        kind: "record",
        record: "BattleCommands"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "classes",
      liblcfName: "classes",
      id: 30,
      codec: {
        kind: "array",
        record: "Class"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "classD1",
      liblcfName: "classD1",
      id: 31,
      codec: { kind: "emptyBlock" },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "battleranimations",
      liblcfName: "battleranimations",
      id: 32,
      codec: {
        kind: "array",
        record: "BattlerAnimation"
      },
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "maniacStringVariables",
      liblcfName: "maniac_string_variables",
      id: 33,
      codec: {
        kind: "array",
        record: "StringVariable"
      }
    }
  ] },
  EventPageCondition: { fields: [
    {
      key: "flags",
      liblcfName: "flags",
      id: 1,
      codec: {
        kind: "flags",
        flagSet: "EventPageCondition"
      },
      isPersistedIfDefault: true
    },
    {
      key: "switchAId",
      liblcfName: "switch_a_id",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "switchBId",
      liblcfName: "switch_b_id",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 1
    },
    {
      key: "variableId",
      liblcfName: "variable_id",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Variable",
      default: 1
    },
    {
      key: "variableValue",
      liblcfName: "variable_value",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "itemId",
      liblcfName: "item_id",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Item",
      default: 1
    },
    {
      key: "actorId",
      liblcfName: "actor_id",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Actor",
      default: 1,
      isPersistedIfDefault: true
    },
    {
      key: "timerSec",
      liblcfName: "timer_sec",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "timer2Sec",
      liblcfName: "timer2_sec",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "compareOperator",
      liblcfName: "compare_operator",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageConditionComparison",
      default: 1,
      is2k3Only: true
    }
  ] },
  MoveRoute: { fields: [
    {
      key: "moveCommands",
      liblcfName: "move_commands",
      id: 12,
      sizeId: 11,
      sizeKind: "byteLength",
      codec: { kind: "moveCommands" },
      isPersistedIfDefault: true
    },
    {
      key: "repeat",
      liblcfName: "repeat",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "skippable",
      liblcfName: "skippable",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    }
  ] },
  EventPage: { fields: [
    {
      key: "condition",
      liblcfName: "condition",
      id: 2,
      codec: {
        kind: "record",
        record: "EventPageCondition"
      },
      isPersistedIfDefault: true
    },
    {
      key: "characterName",
      liblcfName: "character_name",
      id: 21,
      codec: { kind: "string" }
    },
    {
      key: "characterIndex",
      liblcfName: "character_index",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "characterDirection",
      liblcfName: "character_direction",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageDirection",
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "characterPattern",
      liblcfName: "character_pattern",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageFrame",
      default: 1
    },
    {
      key: "translucent",
      liblcfName: "translucent",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      isPersistedIfDefault: true
    },
    {
      key: "moveType",
      liblcfName: "move_type",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageMoveType",
      default: 1,
      isPersistedIfDefault: true
    },
    {
      key: "moveFrequency",
      liblcfName: "move_frequency",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 3
    },
    {
      key: "trigger",
      liblcfName: "trigger",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageTrigger",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "layer",
      liblcfName: "layer",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageLayers",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "overlapForbidden",
      liblcfName: "overlap_forbidden",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      isPersistedIfDefault: true
    },
    {
      key: "animationType",
      liblcfName: "animation_type",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageAnimType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "moveSpeed",
      liblcfName: "move_speed",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageMoveSpeed",
      default: 3
    },
    {
      key: "moveRoute",
      liblcfName: "move_route",
      id: 41,
      codec: {
        kind: "record",
        record: "MoveRoute"
      },
      isPersistedIfDefault: true
    },
    {
      key: "eventCommands",
      liblcfName: "event_commands",
      id: 52,
      sizeId: 51,
      sizeKind: "byteLength",
      isSizePersistedIfDefault: true,
      codec: { kind: "eventCommands" },
      isPersistedIfDefault: true
    }
  ] },
  Event: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "x",
      liblcfName: "x",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "y",
      liblcfName: "y",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "pages",
      liblcfName: "pages",
      id: 5,
      codec: {
        kind: "array",
        record: "EventPage"
      },
      isPersistedIfDefault: true
    }
  ] },
  MapUnit: { fields: [
    {
      key: "chipsetId",
      liblcfName: "chipset_id",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "width",
      liblcfName: "width",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 20
    },
    {
      key: "height",
      liblcfName: "height",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 15
    },
    {
      key: "scrollType",
      liblcfName: "scroll_type",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapScrollType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "parallaxFlag",
      liblcfName: "parallax_flag",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxName",
      liblcfName: "parallax_name",
      id: 32,
      codec: { kind: "string" }
    },
    {
      key: "parallaxLoopX",
      liblcfName: "parallax_loop_x",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxLoopY",
      liblcfName: "parallax_loop_y",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxAutoLoopX",
      liblcfName: "parallax_auto_loop_x",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxSx",
      liblcfName: "parallax_sx",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "parallaxAutoLoopY",
      liblcfName: "parallax_auto_loop_y",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxSy",
      liblcfName: "parallax_sy",
      id: 38,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "generatorFlag",
      liblcfName: "generator_flag",
      id: 40,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "generatorMode",
      liblcfName: "generator_mode",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapGeneratorMode",
      default: 0
    },
    {
      key: "topLevel",
      liblcfName: "top_level",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "generatorTiles",
      liblcfName: "generator_tiles",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapGeneratorTiles",
      default: 0
    },
    {
      key: "generatorWidth",
      liblcfName: "generator_width",
      id: 49,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4
    },
    {
      key: "generatorHeight",
      liblcfName: "generator_height",
      id: 50,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "generatorSurround",
      liblcfName: "generator_surround",
      id: 51,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "generatorUpperWall",
      liblcfName: "generator_upper_wall",
      id: 52,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "generatorFloorB",
      liblcfName: "generator_floor_b",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "generatorFloorC",
      liblcfName: "generator_floor_c",
      id: 54,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "generatorExtraB",
      liblcfName: "generator_extra_b",
      id: 55,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "generatorExtraC",
      liblcfName: "generator_extra_c",
      id: 56,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "generatorX",
      liblcfName: "generator_x",
      id: 60,
      codec: {
        kind: "vector",
        element: "uint32"
      }
    },
    {
      key: "generatorY",
      liblcfName: "generator_y",
      id: 61,
      codec: {
        kind: "vector",
        element: "uint32"
      }
    },
    {
      key: "generatorTileIds",
      liblcfName: "generator_tile_ids",
      id: 62,
      codec: {
        kind: "vector",
        element: "int16"
      }
    },
    {
      key: "lowerLayer",
      liblcfName: "lower_layer",
      id: 71,
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "upperLayer",
      liblcfName: "upper_layer",
      id: 72,
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "events",
      liblcfName: "events",
      id: 81,
      codec: {
        kind: "array",
        record: "Event"
      },
      isPersistedIfDefault: true
    },
    {
      key: "saveCount2k3e",
      liblcfName: "save_count_2k3e",
      id: 90,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "saveCount",
      liblcfName: "save_count",
      id: 91,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  SaveTitle: { fields: [
    {
      key: "timestamp",
      liblcfName: "timestamp",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "heroName",
      liblcfName: "hero_name",
      id: 11,
      codec: { kind: "string" }
    },
    {
      key: "heroLevel",
      liblcfName: "hero_level",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "heroHp",
      liblcfName: "hero_hp",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "face1Name",
      liblcfName: "face1_name",
      id: 21,
      codec: { kind: "string" }
    },
    {
      key: "face1Id",
      liblcfName: "face1_id",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "face2Name",
      liblcfName: "face2_name",
      id: 23,
      codec: { kind: "string" }
    },
    {
      key: "face2Id",
      liblcfName: "face2_id",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "face3Name",
      liblcfName: "face3_name",
      id: 25,
      codec: { kind: "string" }
    },
    {
      key: "face3Id",
      liblcfName: "face3_id",
      id: 26,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "face4Name",
      liblcfName: "face4_name",
      id: 27,
      codec: { kind: "string" }
    },
    {
      key: "face4Id",
      liblcfName: "face4_id",
      id: 28,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  SaveSystem: { fields: [
    {
      key: "scene",
      liblcfName: "scene",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SaveSystemScene",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "frameCount",
      liblcfName: "frame_count",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "graphicsName",
      liblcfName: "graphics_name",
      id: 21,
      codec: { kind: "string" }
    },
    {
      key: "messageStretch",
      liblcfName: "message_stretch",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemStretch",
      default: 0
    },
    {
      key: "fontId",
      liblcfName: "font_id",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemFont",
      default: 0
    },
    {
      key: "switches",
      liblcfName: "switches",
      id: 32,
      sizeId: 31,
      sizeKind: "elementCount",
      codec: {
        kind: "vector",
        element: "boolean"
      },
      isPersistedIfDefault: true
    },
    {
      key: "variables",
      liblcfName: "variables",
      id: 34,
      sizeId: 33,
      sizeKind: "elementCount",
      codec: {
        kind: "vector",
        element: "int32"
      },
      isPersistedIfDefault: true
    },
    {
      key: "messageTransparent",
      liblcfName: "message_transparent",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "messagePosition",
      liblcfName: "message_position",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2
    },
    {
      key: "messagePreventOverlap",
      liblcfName: "message_prevent_overlap",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "messageContinueEvents",
      liblcfName: "message_continue_events",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "faceName",
      liblcfName: "face_name",
      id: 51,
      codec: { kind: "string" }
    },
    {
      key: "faceId",
      liblcfName: "face_id",
      id: 52,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "faceRight",
      liblcfName: "face_right",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "faceFlip",
      liblcfName: "face_flip",
      id: 54,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "eventMessageActive",
      liblcfName: "event_message_active",
      id: 55,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "musicStopping",
      liblcfName: "music_stopping",
      id: 61,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "titleMusic",
      liblcfName: "title_music",
      id: 71,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleMusic",
      liblcfName: "battle_music",
      id: 72,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleEndMusic",
      liblcfName: "battle_end_music",
      id: 73,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "innMusic",
      liblcfName: "inn_music",
      id: 74,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "currentMusic",
      liblcfName: "current_music",
      id: 75,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "beforeVehicleMusic",
      liblcfName: "before_vehicle_music",
      id: 76,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "beforeBattleMusic",
      liblcfName: "before_battle_music",
      id: 77,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "storedMusic",
      liblcfName: "stored_music",
      id: 78,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "boatMusic",
      liblcfName: "boat_music",
      id: 79,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "shipMusic",
      liblcfName: "ship_music",
      id: 80,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "airshipMusic",
      liblcfName: "airship_music",
      id: 81,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "gameoverMusic",
      liblcfName: "gameover_music",
      id: 82,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "cursorSe",
      liblcfName: "cursor_se",
      id: 91,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "decisionSe",
      liblcfName: "decision_se",
      id: 92,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "cancelSe",
      liblcfName: "cancel_se",
      id: 93,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "buzzerSe",
      liblcfName: "buzzer_se",
      id: 94,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "battleSe",
      liblcfName: "battle_se",
      id: 95,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "escapeSe",
      liblcfName: "escape_se",
      id: 96,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "enemyAttackSe",
      liblcfName: "enemy_attack_se",
      id: 97,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "enemyDamagedSe",
      liblcfName: "enemy_damaged_se",
      id: 98,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "actorDamagedSe",
      liblcfName: "actor_damaged_se",
      id: 99,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "dodgeSe",
      liblcfName: "dodge_se",
      id: 100,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "enemyDeathSe",
      liblcfName: "enemy_death_se",
      id: 101,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "itemSe",
      liblcfName: "item_se",
      id: 102,
      codec: {
        kind: "record",
        record: "Sound"
      },
      isPersistedIfDefault: true
    },
    {
      key: "transitionOut",
      liblcfName: "transition_out",
      id: 111,
      codec: {
        kind: "scalar",
        scalar: "int8"
      },
      default: -1,
      isPersistedIfDefault: true
    },
    {
      key: "transitionIn",
      liblcfName: "transition_in",
      id: 112,
      codec: {
        kind: "scalar",
        scalar: "int8"
      },
      default: -1,
      isPersistedIfDefault: true
    },
    {
      key: "battleStartFadeout",
      liblcfName: "battle_start_fadeout",
      id: 113,
      codec: {
        kind: "scalar",
        scalar: "int8"
      },
      default: -1,
      isPersistedIfDefault: true
    },
    {
      key: "battleStartFadein",
      liblcfName: "battle_start_fadein",
      id: 114,
      codec: {
        kind: "scalar",
        scalar: "int8"
      },
      default: -1,
      isPersistedIfDefault: true
    },
    {
      key: "battleEndFadeout",
      liblcfName: "battle_end_fadeout",
      id: 115,
      codec: {
        kind: "scalar",
        scalar: "int8"
      },
      default: -1,
      isPersistedIfDefault: true
    },
    {
      key: "battleEndFadein",
      liblcfName: "battle_end_fadein",
      id: 116,
      codec: {
        kind: "scalar",
        scalar: "int8"
      },
      default: -1,
      isPersistedIfDefault: true
    },
    {
      key: "teleportAllowed",
      liblcfName: "teleport_allowed",
      id: 121,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "escapeAllowed",
      liblcfName: "escape_allowed",
      id: 122,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "saveAllowed",
      liblcfName: "save_allowed",
      id: 123,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "menuAllowed",
      liblcfName: "menu_allowed",
      id: 124,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "background",
      liblcfName: "background",
      id: 125,
      codec: { kind: "string" }
    },
    {
      key: "saveCount",
      liblcfName: "save_count",
      id: 131,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "saveSlot",
      liblcfName: "save_slot",
      id: 132,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "atbMode",
      liblcfName: "atb_mode",
      id: 140,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SaveSystemAtbMode",
      default: 0,
      is2k3Only: true
    },
    {
      key: "maniacStrings",
      liblcfName: "maniac_strings",
      id: 36,
      codec: { kind: "stringVector" }
    },
    {
      key: "maniacMessageWindowWidth",
      liblcfName: "maniac_message_window_width",
      id: 45,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageWindowHeight",
      liblcfName: "maniac_message_window_height",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageFontName",
      liblcfName: "maniac_message_font_name",
      id: 47,
      codec: { kind: "string" }
    },
    {
      key: "maniacMessageFontSize",
      liblcfName: "maniac_message_font_size",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageHookFlags",
      liblcfName: "maniac_message_hook_flags",
      id: 50,
      codec: {
        kind: "flags",
        flagSet: "ManiacMessageHook"
      },
      default: {
        userEvent: false,
        createWindow: false,
        destroyWindow: false,
        textRendering: false
      }
    },
    {
      key: "maniacMessageHookCommonEventId",
      liblcfName: "maniac_message_hook_common_event_id",
      id: 66,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageHookCallbackSystemVariable",
      liblcfName: "maniac_message_hook_callback_system_variable",
      id: 67,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageHookCallbackSystemStringVariable",
      liblcfName: "maniac_message_hook_callback_system_string_variable",
      id: 68,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageHookCallbackUserVariable",
      liblcfName: "maniac_message_hook_callback_user_variable",
      id: 69,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageHookCallbackUserStringVariable",
      liblcfName: "maniac_message_hook_callback_user_string_variable",
      id: 70,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacFrameskip",
      liblcfName: "maniac_frameskip",
      id: 136,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacPictureLimit",
      liblcfName: "maniac_picture_limit",
      id: 137,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacOptions",
      liblcfName: "maniac_options",
      id: 138,
      codec: {
        kind: "vector",
        element: "uint8"
      }
    },
    {
      key: "maniacJoypadBindings",
      liblcfName: "maniac_joypad_bindings",
      id: 139,
      codec: {
        kind: "vector",
        element: "uint8"
      }
    },
    {
      key: "maniacMessageSpacingChar",
      liblcfName: "maniac_message_spacing_char",
      id: 142,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacMessageSpacingLine",
      liblcfName: "maniac_message_spacing_line",
      id: 143,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  SaveScreen: { fields: [
    {
      key: "tintFinishRed",
      liblcfName: "tint_finish_red",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "tintFinishGreen",
      liblcfName: "tint_finish_green",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "tintFinishBlue",
      liblcfName: "tint_finish_blue",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "tintFinishSat",
      liblcfName: "tint_finish_sat",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "tintCurrentRed",
      liblcfName: "tint_current_red",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "tintCurrentGreen",
      liblcfName: "tint_current_green",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "tintCurrentBlue",
      liblcfName: "tint_current_blue",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "tintCurrentSat",
      liblcfName: "tint_current_sat",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "tintTimeLeft",
      liblcfName: "tint_time_left",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "flashContinuous",
      liblcfName: "flash_continuous",
      id: 20,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flashRed",
      liblcfName: "flash_red",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "flashGreen",
      liblcfName: "flash_green",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "flashBlue",
      liblcfName: "flash_blue",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "flashCurrentLevel",
      liblcfName: "flash_current_level",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "flashTimeLeft",
      liblcfName: "flash_time_left",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shakeContinuous",
      liblcfName: "shake_continuous",
      id: 30,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "shakeStrength",
      liblcfName: "shake_strength",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shakeSpeed",
      liblcfName: "shake_speed",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shakePosition",
      liblcfName: "shake_position",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shakePositionY",
      liblcfName: "shake_position_y",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shakeTimeLeft",
      liblcfName: "shake_time_left",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "panX",
      liblcfName: "pan_x",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "panY",
      liblcfName: "pan_y",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "battleanimId",
      liblcfName: "battleanim_id",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "battleanimTarget",
      liblcfName: "battleanim_target",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "battleanimFrame",
      liblcfName: "battleanim_frame",
      id: 45,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "battleanimActive",
      liblcfName: "battleanim_active",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "battleanimGlobal",
      liblcfName: "battleanim_global",
      id: 47,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "weather",
      liblcfName: "weather",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "weatherStrength",
      liblcfName: "weather_strength",
      id: 49,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  SavePicture: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "startX",
      liblcfName: "start_x",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "startY",
      liblcfName: "start_y",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "currentX",
      liblcfName: "current_x",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "currentY",
      liblcfName: "current_y",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "fixedToMap",
      liblcfName: "fixed_to_map",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "currentMagnify",
      liblcfName: "current_magnify",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "currentTopTrans",
      liblcfName: "current_top_trans",
      id: 8,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "useTransparentColor",
      liblcfName: "use_transparent_color",
      id: 9,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "currentRed",
      liblcfName: "current_red",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "currentGreen",
      liblcfName: "current_green",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "currentBlue",
      liblcfName: "current_blue",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "currentSat",
      liblcfName: "current_sat",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "effectMode",
      liblcfName: "effect_mode",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SavePictureEffect",
      default: 0
    },
    {
      key: "currentEffectPower",
      liblcfName: "current_effect_power",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "currentBotTrans",
      liblcfName: "current_bot_trans",
      id: 18,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "spritesheetCols",
      liblcfName: "spritesheet_cols",
      id: 19,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1,
      is2k3Only: true
    },
    {
      key: "spritesheetRows",
      liblcfName: "spritesheet_rows",
      id: 20,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1,
      is2k3Only: true
    },
    {
      key: "spritesheetFrame",
      liblcfName: "spritesheet_frame",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "spritesheetSpeed",
      liblcfName: "spritesheet_speed",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "frames",
      liblcfName: "frames",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "spritesheetPlayOnce",
      liblcfName: "spritesheet_play_once",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "mapLayer",
      liblcfName: "map_layer",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SavePictureMapLayer",
      default: 7
    },
    {
      key: "battleLayer",
      liblcfName: "battle_layer",
      id: 26,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SavePictureBattleLayer",
      default: 0
    },
    {
      key: "flags",
      liblcfName: "flags",
      id: 27,
      codec: {
        kind: "flags",
        flagSet: "SavePicture"
      },
      default: {
        eraseOnMapChange: true,
        eraseOnBattleEnd: false,
        unusedBit: false,
        unusedBit2: false,
        affectedByTint: false,
        affectedByFlash: true,
        affectedByShake: true
      }
    },
    {
      key: "finishX",
      liblcfName: "finish_x",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "finishY",
      liblcfName: "finish_y",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "finishMagnify",
      liblcfName: "finish_magnify",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "finishTopTrans",
      liblcfName: "finish_top_trans",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "finishBotTrans",
      liblcfName: "finish_bot_trans",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "finishRed",
      liblcfName: "finish_red",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "finishGreen",
      liblcfName: "finish_green",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "finishBlue",
      liblcfName: "finish_blue",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "finishSat",
      liblcfName: "finish_sat",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    },
    {
      key: "finishEffectPower",
      liblcfName: "finish_effect_power",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "timeLeft",
      liblcfName: "time_left",
      id: 51,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "currentRotation",
      liblcfName: "current_rotation",
      id: 52,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "currentWaver",
      liblcfName: "current_waver",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgFlip",
      liblcfName: "easyrpg_flip",
      id: 200,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SavePictureEasyRpgFlip",
      default: 0,
      is2k3Only: true
    },
    {
      key: "easyrpgBlendMode",
      liblcfName: "easyrpg_blend_mode",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      is2k3Only: true
    },
    {
      key: "easyrpgType",
      liblcfName: "easyrpg_type",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SavePictureEasyRpgType",
      default: 0,
      is2k3Only: true
    },
    {
      key: "maniacCurrentMagnifyHeight",
      liblcfName: "maniac_current_magnify_height",
      id: 10,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 100
    },
    {
      key: "maniacImageData",
      liblcfName: "maniac_image_data",
      id: 28,
      codec: {
        kind: "vector",
        element: "uint8"
      }
    },
    {
      key: "maniacFinishMagnifyHeight",
      liblcfName: "maniac_finish_magnify_height",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 100
    }
  ] },
  SavePartyLocation: { fields: [
    {
      key: "active",
      liblcfName: "active",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "mapId",
      liblcfName: "map_id",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionX",
      liblcfName: "position_x",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionY",
      liblcfName: "position_y",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "direction",
      liblcfName: "direction",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "facing",
      liblcfName: "facing",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "animFrame",
      liblcfName: "anim_frame",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "transparency",
      liblcfName: "transparency",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "remainingStep",
      liblcfName: "remaining_step",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveFrequency",
      liblcfName: "move_frequency",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2
    },
    {
      key: "layer",
      liblcfName: "layer",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1,
      isPersistedIfDefault: true
    },
    {
      key: "overlapForbidden",
      liblcfName: "overlap_forbidden",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animationType",
      liblcfName: "animation_type",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageAnimType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "lockFacing",
      liblcfName: "lock_facing",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveSpeed",
      liblcfName: "move_speed",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4,
      isPersistedIfDefault: true
    },
    {
      key: "moveRoute",
      liblcfName: "move_route",
      id: 41,
      codec: {
        kind: "record",
        record: "MoveRoute"
      },
      isPersistedIfDefault: true
    },
    {
      key: "moveRouteOverwrite",
      liblcfName: "move_route_overwrite",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteIndex",
      liblcfName: "move_route_index",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveRouteFinished",
      liblcfName: "move_route_finished",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteHidden",
      liblcfName: "sprite_hidden",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteThrough",
      liblcfName: "move_route_through",
      id: 47,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animPaused",
      liblcfName: "anim_paused",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "through",
      liblcfName: "through",
      id: 51,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "stopCount",
      liblcfName: "stop_count",
      id: 52,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "animCount",
      liblcfName: "anim_count",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maxStopCount",
      liblcfName: "max_stop_count",
      id: 54,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "jumping",
      liblcfName: "jumping",
      id: 61,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "beginJumpX",
      liblcfName: "begin_jump_x",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "beginJumpY",
      liblcfName: "begin_jump_y",
      id: 63,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "pause",
      liblcfName: "pause",
      id: 71,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flying",
      liblcfName: "flying",
      id: 72,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteName",
      liblcfName: "sprite_name",
      id: 73,
      codec: { kind: "string" }
    },
    {
      key: "spriteId",
      liblcfName: "sprite_id",
      id: 74,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "processed",
      liblcfName: "processed",
      id: 75,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flashRed",
      liblcfName: "flash_red",
      id: 81,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashGreen",
      liblcfName: "flash_green",
      id: 82,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashBlue",
      liblcfName: "flash_blue",
      id: 83,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashCurrentLevel",
      liblcfName: "flash_current_level",
      id: 84,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "flashTimeLeft",
      liblcfName: "flash_time_left",
      id: 85,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgMoveFailureCount",
      liblcfName: "easyrpg_move_failure_count",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgCloneMapId",
      liblcfName: "easyrpg_clone_map_id",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgCloneEventId",
      liblcfName: "easyrpg_clone_event_id",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgRuntimeFlags",
      liblcfName: "easyrpg_runtime_flags",
      id: 204,
      codec: {
        kind: "flags",
        flagSet: "EasyRpgEventRuntime"
      },
      default: { reserved1: false }
    },
    {
      key: "boarding",
      liblcfName: "boarding",
      id: 101,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "aboard",
      liblcfName: "aboard",
      id: 102,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "vehicle",
      liblcfName: "vehicle",
      id: 103,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SavePartyLocationVehicleType",
      default: 0
    },
    {
      key: "unboarding",
      liblcfName: "unboarding",
      id: 104,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "preboardMoveSpeed",
      liblcfName: "preboard_move_speed",
      id: 105,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4
    },
    {
      key: "menuCalling",
      liblcfName: "menu_calling",
      id: 108,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "panState",
      liblcfName: "pan_state",
      id: 111,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SavePartyLocationPanState",
      default: 1
    },
    {
      key: "panCurrentX",
      liblcfName: "pan_current_x",
      id: 112,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2304
    },
    {
      key: "panCurrentY",
      liblcfName: "pan_current_y",
      id: 113,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1792
    },
    {
      key: "panFinishX",
      liblcfName: "pan_finish_x",
      id: 114,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2304
    },
    {
      key: "panFinishY",
      liblcfName: "pan_finish_y",
      id: 115,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1792
    },
    {
      key: "panSpeed",
      liblcfName: "pan_speed",
      id: 121,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 16
    },
    {
      key: "totalEncounterRate",
      liblcfName: "total_encounter_rate",
      id: 124,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "encounterCalling",
      liblcfName: "encounter_calling",
      id: 125,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "mapSaveCount",
      liblcfName: "map_save_count",
      id: 131,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "databaseSaveCount",
      liblcfName: "database_save_count",
      id: 132,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacHorizontalPanSpeed",
      liblcfName: "maniac_horizontal_pan_speed",
      id: 141,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "maniacVerticalPanSpeed",
      liblcfName: "maniac_vertical_pan_speed",
      id: 142,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    }
  ] },
  SaveVehicleLocation: { fields: [
    {
      key: "active",
      liblcfName: "active",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "mapId",
      liblcfName: "map_id",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionX",
      liblcfName: "position_x",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionY",
      liblcfName: "position_y",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "direction",
      liblcfName: "direction",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "facing",
      liblcfName: "facing",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "animFrame",
      liblcfName: "anim_frame",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "transparency",
      liblcfName: "transparency",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "remainingStep",
      liblcfName: "remaining_step",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveFrequency",
      liblcfName: "move_frequency",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2
    },
    {
      key: "layer",
      liblcfName: "layer",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1,
      isPersistedIfDefault: true
    },
    {
      key: "overlapForbidden",
      liblcfName: "overlap_forbidden",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animationType",
      liblcfName: "animation_type",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageAnimType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "lockFacing",
      liblcfName: "lock_facing",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveSpeed",
      liblcfName: "move_speed",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4,
      isPersistedIfDefault: true
    },
    {
      key: "moveRoute",
      liblcfName: "move_route",
      id: 41,
      codec: {
        kind: "record",
        record: "MoveRoute"
      },
      isPersistedIfDefault: true
    },
    {
      key: "moveRouteOverwrite",
      liblcfName: "move_route_overwrite",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteIndex",
      liblcfName: "move_route_index",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveRouteFinished",
      liblcfName: "move_route_finished",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteHidden",
      liblcfName: "sprite_hidden",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteThrough",
      liblcfName: "move_route_through",
      id: 47,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animPaused",
      liblcfName: "anim_paused",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "through",
      liblcfName: "through",
      id: 51,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "stopCount",
      liblcfName: "stop_count",
      id: 52,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "animCount",
      liblcfName: "anim_count",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maxStopCount",
      liblcfName: "max_stop_count",
      id: 54,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "jumping",
      liblcfName: "jumping",
      id: 61,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "beginJumpX",
      liblcfName: "begin_jump_x",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "beginJumpY",
      liblcfName: "begin_jump_y",
      id: 63,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "pause",
      liblcfName: "pause",
      id: 71,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flying",
      liblcfName: "flying",
      id: 72,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteName",
      liblcfName: "sprite_name",
      id: 73,
      codec: { kind: "string" }
    },
    {
      key: "spriteId",
      liblcfName: "sprite_id",
      id: 74,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "processed",
      liblcfName: "processed",
      id: 75,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flashRed",
      liblcfName: "flash_red",
      id: 81,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashGreen",
      liblcfName: "flash_green",
      id: 82,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashBlue",
      liblcfName: "flash_blue",
      id: 83,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashCurrentLevel",
      liblcfName: "flash_current_level",
      id: 84,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "flashTimeLeft",
      liblcfName: "flash_time_left",
      id: 85,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgMoveFailureCount",
      liblcfName: "easyrpg_move_failure_count",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgCloneMapId",
      liblcfName: "easyrpg_clone_map_id",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgCloneEventId",
      liblcfName: "easyrpg_clone_event_id",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgRuntimeFlags",
      liblcfName: "easyrpg_runtime_flags",
      id: 204,
      codec: {
        kind: "flags",
        flagSet: "EasyRpgEventRuntime"
      },
      default: { reserved1: false }
    },
    {
      key: "vehicle",
      liblcfName: "vehicle",
      id: 101,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SaveVehicleLocationVehicleType",
      default: 0
    },
    {
      key: "remainingAscent",
      liblcfName: "remaining_ascent",
      id: 106,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "remainingDescent",
      liblcfName: "remaining_descent",
      id: 107,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "origSpriteName",
      liblcfName: "orig_sprite_name",
      id: 111,
      codec: { kind: "string" }
    },
    {
      key: "origSpriteId",
      liblcfName: "orig_sprite_id",
      id: 112,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  SaveActor: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" },
      default: "",
      isPersistedIfDefault: true
    },
    {
      key: "title",
      liblcfName: "title",
      id: 2,
      codec: { kind: "string" },
      default: "",
      isPersistedIfDefault: true
    },
    {
      key: "spriteName",
      liblcfName: "sprite_name",
      id: 11,
      codec: { kind: "string" }
    },
    {
      key: "spriteId",
      liblcfName: "sprite_id",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "transparency",
      liblcfName: "transparency",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "faceName",
      liblcfName: "face_name",
      id: 21,
      codec: { kind: "string" }
    },
    {
      key: "faceId",
      liblcfName: "face_id",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "level",
      liblcfName: "level",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "exp",
      liblcfName: "exp",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "hpMod",
      liblcfName: "hp_mod",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "spMod",
      liblcfName: "sp_mod",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "attackMod",
      liblcfName: "attack_mod",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "defenseMod",
      liblcfName: "defense_mod",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "spiritMod",
      liblcfName: "spirit_mod",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "agilityMod",
      liblcfName: "agility_mod",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "skills",
      liblcfName: "skills",
      id: 52,
      sizeId: 51,
      sizeKind: "elementCount",
      isSizePersistedIfDefault: true,
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "equipped",
      liblcfName: "equipped",
      id: 61,
      codec: {
        kind: "vector",
        element: "int16"
      },
      default: [
        0,
        0,
        0,
        0,
        0
      ],
      isPersistedIfDefault: true
    },
    {
      key: "currentHp",
      liblcfName: "current_hp",
      id: 71,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "currentSp",
      liblcfName: "current_sp",
      id: 72,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "battleCommands",
      liblcfName: "battle_commands",
      id: 80,
      codec: {
        kind: "vector",
        element: "int32"
      },
      default: [
        -1,
        -1,
        -1,
        -1,
        -1,
        -1,
        -1
      ],
      isPersistedIfDefault: true,
      is2k3Only: true
    },
    {
      key: "status",
      liblcfName: "status",
      id: 82,
      sizeId: 81,
      sizeKind: "elementCount",
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "changedBattleCommands",
      liblcfName: "changed_battle_commands",
      id: 83,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "classId",
      liblcfName: "class_id",
      id: 90,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Class",
      default: -1
    },
    {
      key: "row",
      liblcfName: "row",
      id: 91,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SaveActorRowType",
      default: 0,
      is2k3Only: true
    },
    {
      key: "twoWeapon",
      liblcfName: "two_weapon",
      id: 92,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "lockEquipment",
      liblcfName: "lock_equipment",
      id: 93,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "autoBattle",
      liblcfName: "auto_battle",
      id: 94,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "superGuard",
      liblcfName: "super_guard",
      id: 95,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false,
      is2k3Only: true
    },
    {
      key: "battlerAnimation",
      liblcfName: "battler_animation",
      id: 96,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "BattlerAnimation",
      default: 0,
      is2k3Only: true
    }
  ] },
  SaveInventory: { fields: [
    {
      key: "party",
      liblcfName: "party",
      id: 2,
      sizeId: 1,
      sizeKind: "elementCount",
      isSizePersistedIfDefault: true,
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "itemIds",
      liblcfName: "item_ids",
      id: 12,
      sizeId: 11,
      sizeKind: "elementCount",
      isSizePersistedIfDefault: true,
      codec: {
        kind: "vector",
        element: "int16"
      },
      isPersistedIfDefault: true
    },
    {
      key: "itemCounts",
      liblcfName: "item_counts",
      id: 13,
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "itemUsage",
      liblcfName: "item_usage",
      id: 14,
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "gold",
      liblcfName: "gold",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "timer1Frames",
      liblcfName: "timer1_frames",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "timer1Active",
      liblcfName: "timer1_active",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "timer1Visible",
      liblcfName: "timer1_visible",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "timer1Battle",
      liblcfName: "timer1_battle",
      id: 26,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "timer2Frames",
      liblcfName: "timer2_frames",
      id: 27,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "timer2Active",
      liblcfName: "timer2_active",
      id: 28,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "timer2Visible",
      liblcfName: "timer2_visible",
      id: 29,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "timer2Battle",
      liblcfName: "timer2_battle",
      id: 30,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "battles",
      liblcfName: "battles",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "defeats",
      liblcfName: "defeats",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "escapes",
      liblcfName: "escapes",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "victories",
      liblcfName: "victories",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "turns",
      liblcfName: "turns",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "steps",
      liblcfName: "steps",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  SaveTarget: { fields: [
    {
      key: "mapId",
      liblcfName: "map_id",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "mapX",
      liblcfName: "map_x",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "mapY",
      liblcfName: "map_y",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "switchOn",
      liblcfName: "switch_on",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "switchId",
      liblcfName: "switch_id",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "Switch",
      default: 0
    }
  ] },
  SaveEventExecFrame: { fields: [
    {
      key: "commands",
      liblcfName: "commands",
      id: 2,
      sizeId: 1,
      sizeKind: "byteLength",
      isSizePersistedIfDefault: true,
      codec: { kind: "eventCommands" },
      isPersistedIfDefault: true
    },
    {
      key: "currentCommand",
      liblcfName: "current_command",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "eventId",
      liblcfName: "event_id",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "triggeredByDecisionKey",
      liblcfName: "triggered_by_decision_key",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "subcommandPath",
      liblcfName: "subcommand_path",
      id: 22,
      sizeId: 21,
      sizeKind: "byteLength",
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "maniacEventInfo",
      liblcfName: "maniac_event_info",
      id: 14,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "ManiacEventInfo",
      default: 0
    },
    {
      key: "maniacEventId",
      liblcfName: "maniac_event_id",
      id: 15,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacEventPageId",
      liblcfName: "maniac_event_page_id",
      id: 16,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacLoopInfoSize",
      liblcfName: "maniac_loop_info_size",
      id: 17,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maniacLoopInfo",
      liblcfName: "maniac_loop_info",
      id: 18,
      codec: {
        kind: "vector",
        element: "int32"
      }
    },
    {
      key: "easyrpgRuntimeFlags",
      liblcfName: "easyrpg_runtime_flags",
      id: 204,
      codec: {
        kind: "flags",
        flagSet: "EasyRpgFrameRuntime"
      },
      default: { reserved1: false }
    }
  ] },
  SaveEventExecState: { fields: [
    {
      key: "stack",
      liblcfName: "stack",
      id: 1,
      codec: {
        kind: "array",
        record: "SaveEventExecFrame"
      },
      isPersistedIfDefault: true
    },
    {
      key: "showMessage",
      liblcfName: "show_message",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "abortOnEscape",
      liblcfName: "abort_on_escape",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "waitMovement",
      liblcfName: "wait_movement",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "keyinputWait",
      liblcfName: "keyinput_wait",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "keyinputVariable",
      liblcfName: "keyinput_variable",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "uint8"
      },
      default: 0
    },
    {
      key: "keyinputAllDirections",
      liblcfName: "keyinput_all_directions",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "keyinputDecision",
      liblcfName: "keyinput_decision",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinputCancel",
      liblcfName: "keyinput_cancel",
      id: 25,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2kshift2k3numbers",
      liblcfName: "keyinput_2kshift_2k3numbers",
      id: 26,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2kdown2k3operators",
      liblcfName: "keyinput_2kdown_2k3operators",
      id: 27,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2kleft2k3shift",
      liblcfName: "keyinput_2kleft_2k3shift",
      id: 28,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2kright",
      liblcfName: "keyinput_2kright",
      id: 29,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2kup",
      liblcfName: "keyinput_2kup",
      id: 30,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "waitTime",
      liblcfName: "wait_time",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinputTimeVariable",
      liblcfName: "keyinput_time_variable",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2k3down",
      liblcfName: "keyinput_2k3down",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2k3left",
      liblcfName: "keyinput_2k3left",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2k3right",
      liblcfName: "keyinput_2k3right",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinput2k3up",
      liblcfName: "keyinput_2k3up",
      id: 38,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "keyinputTimed",
      liblcfName: "keyinput_timed",
      id: 41,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "waitKeyEnter",
      liblcfName: "wait_key_enter",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgActive",
      liblcfName: "easyrpg_active",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "easyrpgString",
      liblcfName: "easyrpg_string",
      id: 202,
      codec: { kind: "string" }
    },
    {
      key: "easyrpgParameters",
      liblcfName: "easyrpg_parameters",
      id: 203,
      codec: {
        kind: "vector",
        element: "int32"
      }
    },
    {
      key: "easyrpgRuntimeFlags",
      liblcfName: "easyrpg_runtime_flags",
      id: 204,
      codec: {
        kind: "flags",
        flagSet: "EasyRpgStateRuntime"
      },
      default: {
        confOverrideActive: false,
        reserved1: false,
        reserved2: false,
        reserved3: false,
        patchDestinyOn: false,
        patchDestinyOff: false,
        patchDynrpgOn: false,
        patchDynrpgOff: false,
        patchManiacOn: false,
        patchManiacOff: false,
        patchCommonThisEventOn: false,
        patchCommonThisEventOff: false,
        patchUnlockPicsOn: false,
        patchUnlockPicsOff: false,
        patchKeypatchOn: false,
        patchKeypatchOff: false,
        patchRpg2k3CmdsOn: false,
        patchRpg2k3CmdsOff: false,
        useRpg2kBattleSystemOn: false,
        useRpg2kBattleSystemOff: false
      }
    }
  ] },
  SaveMapEventBase: { fields: [
    {
      key: "active",
      liblcfName: "active",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "mapId",
      liblcfName: "map_id",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionX",
      liblcfName: "position_x",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionY",
      liblcfName: "position_y",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "direction",
      liblcfName: "direction",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "facing",
      liblcfName: "facing",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "animFrame",
      liblcfName: "anim_frame",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "transparency",
      liblcfName: "transparency",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "remainingStep",
      liblcfName: "remaining_step",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveFrequency",
      liblcfName: "move_frequency",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2
    },
    {
      key: "layer",
      liblcfName: "layer",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1,
      isPersistedIfDefault: true
    },
    {
      key: "overlapForbidden",
      liblcfName: "overlap_forbidden",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animationType",
      liblcfName: "animation_type",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageAnimType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "lockFacing",
      liblcfName: "lock_facing",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveSpeed",
      liblcfName: "move_speed",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4,
      isPersistedIfDefault: true
    },
    {
      key: "moveRoute",
      liblcfName: "move_route",
      id: 41,
      codec: {
        kind: "record",
        record: "MoveRoute"
      },
      isPersistedIfDefault: true
    },
    {
      key: "moveRouteOverwrite",
      liblcfName: "move_route_overwrite",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteIndex",
      liblcfName: "move_route_index",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveRouteFinished",
      liblcfName: "move_route_finished",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteHidden",
      liblcfName: "sprite_hidden",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteThrough",
      liblcfName: "move_route_through",
      id: 47,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animPaused",
      liblcfName: "anim_paused",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "through",
      liblcfName: "through",
      id: 51,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "stopCount",
      liblcfName: "stop_count",
      id: 52,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "animCount",
      liblcfName: "anim_count",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maxStopCount",
      liblcfName: "max_stop_count",
      id: 54,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "jumping",
      liblcfName: "jumping",
      id: 61,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "beginJumpX",
      liblcfName: "begin_jump_x",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "beginJumpY",
      liblcfName: "begin_jump_y",
      id: 63,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "pause",
      liblcfName: "pause",
      id: 71,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flying",
      liblcfName: "flying",
      id: 72,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteName",
      liblcfName: "sprite_name",
      id: 73,
      codec: { kind: "string" }
    },
    {
      key: "spriteId",
      liblcfName: "sprite_id",
      id: 74,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "processed",
      liblcfName: "processed",
      id: 75,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flashRed",
      liblcfName: "flash_red",
      id: 81,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashGreen",
      liblcfName: "flash_green",
      id: 82,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashBlue",
      liblcfName: "flash_blue",
      id: 83,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashCurrentLevel",
      liblcfName: "flash_current_level",
      id: 84,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "flashTimeLeft",
      liblcfName: "flash_time_left",
      id: 85,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgMoveFailureCount",
      liblcfName: "easyrpg_move_failure_count",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgCloneMapId",
      liblcfName: "easyrpg_clone_map_id",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgCloneEventId",
      liblcfName: "easyrpg_clone_event_id",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgRuntimeFlags",
      liblcfName: "easyrpg_runtime_flags",
      id: 204,
      codec: {
        kind: "flags",
        flagSet: "EasyRpgEventRuntime"
      },
      default: { reserved1: false }
    }
  ] },
  SaveMapEvent: { fields: [
    {
      key: "active",
      liblcfName: "active",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: true
    },
    {
      key: "mapId",
      liblcfName: "map_id",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionX",
      liblcfName: "position_x",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "positionY",
      liblcfName: "position_y",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "direction",
      liblcfName: "direction",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "facing",
      liblcfName: "facing",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2,
      isPersistedIfDefault: true
    },
    {
      key: "animFrame",
      liblcfName: "anim_frame",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1
    },
    {
      key: "transparency",
      liblcfName: "transparency",
      id: 24,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "remainingStep",
      liblcfName: "remaining_step",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveFrequency",
      liblcfName: "move_frequency",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 2
    },
    {
      key: "layer",
      liblcfName: "layer",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 1,
      isPersistedIfDefault: true
    },
    {
      key: "overlapForbidden",
      liblcfName: "overlap_forbidden",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animationType",
      liblcfName: "animation_type",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "EventPageAnimType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "lockFacing",
      liblcfName: "lock_facing",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveSpeed",
      liblcfName: "move_speed",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4,
      isPersistedIfDefault: true
    },
    {
      key: "moveRoute",
      liblcfName: "move_route",
      id: 41,
      codec: {
        kind: "record",
        record: "MoveRoute"
      },
      isPersistedIfDefault: true
    },
    {
      key: "moveRouteOverwrite",
      liblcfName: "move_route_overwrite",
      id: 42,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteIndex",
      liblcfName: "move_route_index",
      id: 43,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "moveRouteFinished",
      liblcfName: "move_route_finished",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteHidden",
      liblcfName: "sprite_hidden",
      id: 46,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "moveRouteThrough",
      liblcfName: "move_route_through",
      id: 47,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "animPaused",
      liblcfName: "anim_paused",
      id: 48,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "through",
      liblcfName: "through",
      id: 51,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "stopCount",
      liblcfName: "stop_count",
      id: 52,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "animCount",
      liblcfName: "anim_count",
      id: 53,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "maxStopCount",
      liblcfName: "max_stop_count",
      id: 54,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "jumping",
      liblcfName: "jumping",
      id: 61,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "beginJumpX",
      liblcfName: "begin_jump_x",
      id: 62,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "beginJumpY",
      liblcfName: "begin_jump_y",
      id: 63,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "pause",
      liblcfName: "pause",
      id: 71,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flying",
      liblcfName: "flying",
      id: 72,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "spriteName",
      liblcfName: "sprite_name",
      id: 73,
      codec: { kind: "string" }
    },
    {
      key: "spriteId",
      liblcfName: "sprite_id",
      id: 74,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "processed",
      liblcfName: "processed",
      id: 75,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "flashRed",
      liblcfName: "flash_red",
      id: 81,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashGreen",
      liblcfName: "flash_green",
      id: 82,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashBlue",
      liblcfName: "flash_blue",
      id: 83,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "flashCurrentLevel",
      liblcfName: "flash_current_level",
      id: 84,
      codec: {
        kind: "scalar",
        scalar: "double"
      },
      default: 0
    },
    {
      key: "flashTimeLeft",
      liblcfName: "flash_time_left",
      id: 85,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgMoveFailureCount",
      liblcfName: "easyrpg_move_failure_count",
      id: 201,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "easyrpgCloneMapId",
      liblcfName: "easyrpg_clone_map_id",
      id: 202,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgCloneEventId",
      liblcfName: "easyrpg_clone_event_id",
      id: 203,
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "easyrpgRuntimeFlags",
      liblcfName: "easyrpg_runtime_flags",
      id: 204,
      codec: {
        kind: "flags",
        flagSet: "EasyRpgEventRuntime"
      },
      default: { reserved1: false }
    },
    {
      key: "waitingExecution",
      liblcfName: "waiting_execution",
      id: 101,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "originalMoveRouteIndex",
      liblcfName: "original_move_route_index",
      id: 102,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "triggeredByDecisionKey",
      liblcfName: "triggered_by_decision_key",
      id: 103,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallelEventExecstate",
      liblcfName: "parallel_event_execstate",
      id: 108,
      codec: {
        kind: "record",
        record: "SaveEventExecState"
      },
      isPersistedIfDefault: true
    }
  ] },
  SaveMapInfo: { fields: [
    {
      key: "positionX",
      liblcfName: "position_x",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "positionY",
      liblcfName: "position_y",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "encounterSteps",
      liblcfName: "encounter_steps",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: -1
    },
    {
      key: "chipsetId",
      liblcfName: "chipset_id",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "events",
      liblcfName: "events",
      id: 11,
      codec: {
        kind: "array",
        record: "SaveMapEvent"
      },
      isPersistedIfDefault: true
    },
    {
      key: "lowerTiles",
      liblcfName: "lower_tiles",
      id: 21,
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "upperTiles",
      liblcfName: "upper_tiles",
      id: 22,
      codec: {
        kind: "vector",
        element: "uint8"
      },
      isPersistedIfDefault: true
    },
    {
      key: "parallaxName",
      liblcfName: "parallax_name",
      id: 32,
      codec: { kind: "string" }
    },
    {
      key: "parallaxHorz",
      liblcfName: "parallax_horz",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxVert",
      liblcfName: "parallax_vert",
      id: 34,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxHorzAuto",
      liblcfName: "parallax_horz_auto",
      id: 35,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxHorzSpeed",
      liblcfName: "parallax_horz_speed",
      id: 36,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "parallaxVertAuto",
      liblcfName: "parallax_vert_auto",
      id: 37,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "parallaxVertSpeed",
      liblcfName: "parallax_vert_speed",
      id: 38,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  SaveCommonEvent: { fields: [{
    key: "parallelEventExecstate",
    liblcfName: "parallel_event_execstate",
    id: 1,
    codec: {
      kind: "record",
      record: "SaveEventExecState"
    },
    isPersistedIfDefault: true
  }] },
  SavePanorama: { fields: [{
    key: "panX",
    liblcfName: "pan_x",
    id: 1,
    codec: {
      kind: "scalar",
      scalar: "berInt"
    },
    default: 0
  }, {
    key: "panY",
    liblcfName: "pan_y",
    id: 2,
    codec: {
      kind: "scalar",
      scalar: "berInt"
    },
    default: 0
  }] },
  Save: { fields: [
    {
      key: "title",
      liblcfName: "title",
      id: 100,
      codec: {
        kind: "record",
        record: "SaveTitle"
      }
    },
    {
      key: "system",
      liblcfName: "system",
      id: 101,
      codec: {
        kind: "record",
        record: "SaveSystem"
      },
      isPersistedIfDefault: true
    },
    {
      key: "screen",
      liblcfName: "screen",
      id: 102,
      codec: {
        kind: "record",
        record: "SaveScreen"
      },
      isPersistedIfDefault: true
    },
    {
      key: "pictures",
      liblcfName: "pictures",
      id: 103,
      codec: {
        kind: "array",
        record: "SavePicture"
      },
      isPersistedIfDefault: true
    },
    {
      key: "partyLocation",
      liblcfName: "party_location",
      id: 104,
      codec: {
        kind: "record",
        record: "SavePartyLocation"
      },
      isPersistedIfDefault: true
    },
    {
      key: "boatLocation",
      liblcfName: "boat_location",
      id: 105,
      codec: {
        kind: "record",
        record: "SaveVehicleLocation"
      },
      isPersistedIfDefault: true
    },
    {
      key: "shipLocation",
      liblcfName: "ship_location",
      id: 106,
      codec: {
        kind: "record",
        record: "SaveVehicleLocation"
      },
      isPersistedIfDefault: true
    },
    {
      key: "airshipLocation",
      liblcfName: "airship_location",
      id: 107,
      codec: {
        kind: "record",
        record: "SaveVehicleLocation"
      },
      isPersistedIfDefault: true
    },
    {
      key: "actors",
      liblcfName: "actors",
      id: 108,
      codec: {
        kind: "array",
        record: "SaveActor"
      },
      isPersistedIfDefault: true
    },
    {
      key: "inventory",
      liblcfName: "inventory",
      id: 109,
      codec: {
        kind: "record",
        record: "SaveInventory"
      },
      isPersistedIfDefault: true
    },
    {
      key: "targets",
      liblcfName: "targets",
      id: 110,
      codec: {
        kind: "array",
        record: "SaveTarget"
      },
      isPersistedIfDefault: true
    },
    {
      key: "mapInfo",
      liblcfName: "map_info",
      id: 111,
      codec: {
        kind: "record",
        record: "SaveMapInfo"
      },
      isPersistedIfDefault: true
    },
    {
      key: "panorama",
      liblcfName: "panorama",
      id: 112,
      codec: {
        kind: "record",
        record: "SavePanorama"
      },
      isPersistedIfDefault: true
    },
    {
      key: "foregroundEventExecstate",
      liblcfName: "foreground_event_execstate",
      id: 113,
      codec: {
        kind: "record",
        record: "SaveEventExecState"
      },
      isPersistedIfDefault: true
    },
    {
      key: "commonEvents",
      liblcfName: "common_events",
      id: 114,
      codec: {
        kind: "array",
        record: "SaveCommonEvent"
      },
      isPersistedIfDefault: true
    },
    {
      key: "easyrpgData",
      liblcfName: "easyrpg_data",
      id: 200,
      codec: {
        kind: "record",
        record: "SaveEasyRpgData"
      }
    }
  ] },
  Rect: { fields: [
    {
      key: "l",
      liblcfName: "l",
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "t",
      liblcfName: "t",
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "r",
      liblcfName: "r",
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    },
    {
      key: "b",
      liblcfName: "b",
      codec: {
        kind: "scalar",
        scalar: "uint32"
      },
      default: 0
    }
  ] },
  Encounter: { fields: [{
    key: "troopId",
    liblcfName: "troop_id",
    id: 1,
    codec: {
      kind: "scalar",
      scalar: "berInt"
    },
    refRecord: "Troop",
    default: 0
  }] },
  MapInfo: { fields: [
    {
      key: "name",
      liblcfName: "name",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "parentMap",
      liblcfName: "parent_map",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "MapUnit",
      default: 0
    },
    {
      key: "indentation",
      liblcfName: "indentation",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "type",
      liblcfName: "type",
      id: 4,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "TreeMapMapType",
      default: -1
    },
    {
      key: "scrollbarX",
      liblcfName: "scrollbar_x",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "scrollbarY",
      liblcfName: "scrollbar_y",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "expandedNode",
      liblcfName: "expanded_node",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "boolean"
      },
      default: false
    },
    {
      key: "musicType",
      liblcfName: "music_type",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapInfoMusicType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "music",
      liblcfName: "music",
      id: 12,
      codec: {
        kind: "record",
        record: "Music"
      },
      isPersistedIfDefault: true
    },
    {
      key: "backgroundType",
      liblcfName: "background_type",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapInfoBGMType",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "backgroundName",
      liblcfName: "background_name",
      id: 22,
      codec: { kind: "string" }
    },
    {
      key: "teleport",
      liblcfName: "teleport",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapInfoTriState",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "escape",
      liblcfName: "escape",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapInfoTriState",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "save",
      liblcfName: "save",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "MapInfoTriState",
      default: 0,
      isPersistedIfDefault: true
    },
    {
      key: "encounters",
      liblcfName: "encounters",
      id: 41,
      codec: {
        kind: "array",
        record: "Encounter"
      },
      isPersistedIfDefault: true
    },
    {
      key: "encounterSteps",
      liblcfName: "encounter_steps",
      id: 44,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 25
    },
    {
      key: "areaRect",
      liblcfName: "area_rect",
      id: 51,
      codec: {
        kind: "rawField",
        record: "Rect"
      },
      isPersistedIfDefault: true
    }
  ] },
  Start: { fields: [
    {
      key: "partyMapId",
      liblcfName: "party_map_id",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "MapUnit",
      default: 0
    },
    {
      key: "partyX",
      liblcfName: "party_x",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "partyY",
      liblcfName: "party_y",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "boatMapId",
      liblcfName: "boat_map_id",
      id: 11,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "MapUnit",
      default: 0
    },
    {
      key: "boatX",
      liblcfName: "boat_x",
      id: 12,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "boatY",
      liblcfName: "boat_y",
      id: 13,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shipMapId",
      liblcfName: "ship_map_id",
      id: 21,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "MapUnit",
      default: 0
    },
    {
      key: "shipX",
      liblcfName: "ship_x",
      id: 22,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "shipY",
      liblcfName: "ship_y",
      id: 23,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "airshipMapId",
      liblcfName: "airship_map_id",
      id: 31,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      refRecord: "MapUnit",
      default: 0
    },
    {
      key: "airshipX",
      liblcfName: "airship_x",
      id: 32,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "airshipY",
      liblcfName: "airship_y",
      id: 33,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    }
  ] },
  TreeMap: { fields: [
    {
      key: "maps",
      liblcfName: "maps",
      codec: {
        kind: "array",
        record: "MapInfo"
      },
      isPersistedIfDefault: true
    },
    {
      key: "treeOrder",
      liblcfName: "tree_order",
      codec: {
        kind: "vector",
        element: "int32"
      },
      isPersistedIfDefault: true
    },
    {
      key: "activeNode",
      liblcfName: "active_node",
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "start",
      liblcfName: "start",
      codec: {
        kind: "record",
        record: "Start"
      }
    }
  ] },
  StringVariable: { fields: [{
    key: "name",
    liblcfName: "name",
    id: 1,
    codec: { kind: "string" }
  }] },
  SaveEasyRpgData: { fields: [
    {
      key: "version",
      liblcfName: "version",
      id: 1,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "codepage",
      liblcfName: "codepage",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "windows",
      liblcfName: "windows",
      id: 100,
      codec: {
        kind: "array",
        record: "SaveEasyRpgWindow"
      }
    }
  ] },
  SaveEasyRpgWindow: { fields: [
    {
      key: "texts",
      liblcfName: "texts",
      id: 1,
      codec: {
        kind: "array",
        record: "SaveEasyRpgText"
      }
    },
    {
      key: "width",
      liblcfName: "width",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "height",
      liblcfName: "height",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "systemName",
      liblcfName: "system_name",
      id: 4,
      codec: { kind: "string" }
    },
    {
      key: "messageStretch",
      liblcfName: "message_stretch",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      enumRef: "SystemStretch",
      default: 0
    },
    {
      key: "flags",
      liblcfName: "flags",
      id: 6,
      codec: {
        kind: "flags",
        flagSet: "SaveEasyRpgWindow"
      },
      default: {
        drawFrame: true,
        borderMargin: true
      }
    }
  ] },
  SaveEasyRpgText: { fields: [
    {
      key: "text",
      liblcfName: "text",
      id: 1,
      codec: { kind: "string" }
    },
    {
      key: "positionX",
      liblcfName: "position_x",
      id: 2,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "positionY",
      liblcfName: "position_y",
      id: 3,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "fontName",
      liblcfName: "font_name",
      id: 4,
      codec: { kind: "string" }
    },
    {
      key: "fontSize",
      liblcfName: "font_size",
      id: 5,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 12
    },
    {
      key: "letterSpacing",
      liblcfName: "letter_spacing",
      id: 6,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 0
    },
    {
      key: "lineSpacing",
      liblcfName: "line_spacing",
      id: 7,
      codec: {
        kind: "scalar",
        scalar: "berInt"
      },
      default: 4
    },
    {
      key: "flags",
      liblcfName: "flags",
      id: 8,
      codec: {
        kind: "flags",
        flagSet: "SaveEasyRpgText"
      },
      default: {
        drawGradient: true,
        drawShadow: true,
        bold: false,
        italic: false
      }
    }
  ] }
};
var FLAG_SETS = {
  TroopPageCondition: [
    { key: "switchA" },
    { key: "switchB" },
    { key: "variable" },
    { key: "turn" },
    { key: "fatigue" },
    { key: "enemyHp" },
    { key: "actorHp" },
    {
      key: "turnEnemy",
      is2k3Only: true
    },
    {
      key: "turnActor",
      is2k3Only: true
    },
    {
      key: "commandActor",
      is2k3Only: true
    }
  ],
  Terrain: [
    {
      key: "backParty",
      is2k3Only: true
    },
    {
      key: "backEnemies",
      is2k3Only: true
    },
    {
      key: "lateralParty",
      is2k3Only: true
    },
    {
      key: "lateralEnemies",
      is2k3Only: true
    }
  ],
  EventPageCondition: [
    { key: "switchA" },
    { key: "switchB" },
    { key: "variable" },
    { key: "item" },
    { key: "actor" },
    { key: "timer" },
    {
      key: "timer2",
      is2k3Only: true
    }
  ],
  ManiacMessageHook: [
    { key: "userEvent" },
    { key: "createWindow" },
    { key: "destroyWindow" },
    { key: "textRendering" }
  ],
  SavePicture: [
    {
      key: "eraseOnMapChange",
      is2k3Only: true
    },
    {
      key: "eraseOnBattleEnd",
      is2k3Only: true
    },
    {
      key: "unusedBit",
      is2k3Only: true
    },
    {
      key: "unusedBit2",
      is2k3Only: true
    },
    {
      key: "affectedByTint",
      is2k3Only: true
    },
    {
      key: "affectedByFlash",
      is2k3Only: true
    },
    {
      key: "affectedByShake",
      is2k3Only: true
    }
  ],
  EasyRpgEventRuntime: [{ key: "reserved1" }],
  EasyRpgFrameRuntime: [{ key: "reserved1" }],
  EasyRpgStateRuntime: [
    { key: "confOverrideActive" },
    { key: "reserved1" },
    { key: "reserved2" },
    { key: "reserved3" },
    { key: "patchDestinyOn" },
    { key: "patchDestinyOff" },
    { key: "patchDynrpgOn" },
    { key: "patchDynrpgOff" },
    { key: "patchManiacOn" },
    { key: "patchManiacOff" },
    { key: "patchCommonThisEventOn" },
    { key: "patchCommonThisEventOff" },
    { key: "patchUnlockPicsOn" },
    { key: "patchUnlockPicsOff" },
    { key: "patchKeypatchOn" },
    { key: "patchKeypatchOff" },
    { key: "patchRpg2k3CmdsOn" },
    { key: "patchRpg2k3CmdsOff" },
    { key: "useRpg2kBattleSystemOn" },
    { key: "useRpg2kBattleSystemOff" }
  ],
  SaveEasyRpgWindow: [{ key: "drawFrame" }, { key: "borderMargin" }],
  SaveEasyRpgText: [
    { key: "drawGradient" },
    { key: "drawShadow" },
    { key: "bold" },
    { key: "italic" }
  ]
};
var EventCommandCode = {
  END: 10,
  CallCommonEvent: 1005,
  ForceFlee: 1006,
  EnableCombo: 1007,
  ChangeClass: 1008,
  ChangeBattleCommands: 1009,
  OpenLoadMenu: 5001,
  ExitGame: 5002,
  ToggleAtbMode: 5003,
  ToggleFullscreen: 5004,
  OpenVideoOptions: 5005,
  ShowMessage: 10110,
  MessageOptions: 10120,
  ChangeFaceGraphic: 10130,
  ShowChoice: 10140,
  InputNumber: 10150,
  ControlSwitches: 10210,
  ControlVars: 10220,
  TimerOperation: 10230,
  ChangeGold: 10310,
  ChangeItems: 10320,
  ChangePartyMembers: 10330,
  ChangeExp: 10410,
  ChangeLevel: 10420,
  ChangeParameters: 10430,
  ChangeSkills: 10440,
  ChangeEquipment: 10450,
  ChangeHP: 10460,
  ChangeSP: 10470,
  ChangeCondition: 10480,
  FullHeal: 10490,
  SimulatedAttack: 10500,
  ChangeHeroName: 10610,
  ChangeHeroTitle: 10620,
  ChangeSpriteAssociation: 10630,
  ChangeActorFace: 10640,
  ChangeVehicleGraphic: 10650,
  ChangeSystemBGM: 10660,
  ChangeSystemSFX: 10670,
  ChangeSystemGraphics: 10680,
  ChangeScreenTransitions: 10690,
  EnemyEncounter: 10710,
  OpenShop: 10720,
  ShowInn: 10730,
  EnterHeroName: 10740,
  Teleport: 10810,
  MemorizeLocation: 10820,
  RecallToLocation: 10830,
  EnterExitVehicle: 10840,
  SetVehicleLocation: 10850,
  ChangeEventLocation: 10860,
  TradeEventLocations: 10870,
  StoreTerrainID: 10910,
  StoreEventID: 10920,
  EraseScreen: 11010,
  ShowScreen: 11020,
  TintScreen: 11030,
  FlashScreen: 11040,
  ShakeScreen: 11050,
  PanScreen: 11060,
  WeatherEffects: 11070,
  ShowPicture: 11110,
  MovePicture: 11120,
  ErasePicture: 11130,
  ShowBattleAnimation: 11210,
  PlayerVisibility: 11310,
  FlashSprite: 11320,
  MoveEvent: 11330,
  ProceedWithMovement: 11340,
  HaltAllMovement: 11350,
  Wait: 11410,
  PlayBGM: 11510,
  FadeOutBGM: 11520,
  MemorizeBGM: 11530,
  PlayMemorizedBGM: 11540,
  PlaySound: 11550,
  PlayMovie: 11560,
  KeyInputProc: 11610,
  ChangeMapTileset: 11710,
  ChangePBG: 11720,
  ChangeEncounterSteps: 11740,
  TileSubstitution: 11750,
  TeleportTargets: 11810,
  ChangeTeleportAccess: 11820,
  EscapeTarget: 11830,
  ChangeEscapeAccess: 11840,
  OpenSaveMenu: 11910,
  ChangeSaveAccess: 11930,
  OpenMainMenu: 11950,
  ChangeMainMenuAccess: 11960,
  ConditionalBranch: 12010,
  Label: 12110,
  JumpToLabel: 12120,
  Loop: 12210,
  BreakLoop: 12220,
  EndEventProcessing: 12310,
  EraseEvent: 12320,
  CallEvent: 12330,
  Comment: 12410,
  GameOver: 12420,
  ReturntoTitleScreen: 12510,
  ChangeMonsterHP: 13110,
  ChangeMonsterMP: 13120,
  ChangeMonsterCondition: 13130,
  ShowHiddenMonster: 13150,
  ChangeBattleBG: 13210,
  ShowBattleAnimationB: 13260,
  ConditionalBranchB: 13310,
  TerminateBattle: 13410,
  ShowMessage2: 20110,
  ShowChoiceOption: 20140,
  ShowChoiceEnd: 20141,
  VictoryHandler: 20710,
  EscapeHandler: 20711,
  DefeatHandler: 20712,
  EndBattle: 20713,
  Transaction: 20720,
  NoTransaction: 20721,
  EndShop: 20722,
  Stay: 20730,
  NoStay: 20731,
  EndInn: 20732,
  ElseBranch: 22010,
  EndBranch: 22011,
  EndLoop: 22210,
  Comment2: 22410,
  ElseBranchB: 23310,
  EndBranchB: 23311,
  EasyRpgTriggerEventAt: 2002,
  EasyRpgPathfinder: 2003,
  EasyRpgCallMovementAction: 2050,
  EasyRpgWaitForSingleMovement: 2051,
  EasyRpgAnimateVariable: 2052,
  EasyRpgSetInterpreterFlag: 2053,
  EasyRpgProcessJson: 2055,
  EasyRpgCloneMapEvent: 2056,
  EasyRpgDestroyMapEvent: 2057,
  EasyRpgStringPictureMenu: 2058,
  ManiacGetSaveInfo: 3001,
  ManiacSave: 3002,
  ManiacLoad: 3003,
  ManiacEndLoadProcess: 3004,
  ManiacGetMousePosition: 3005,
  ManiacSetMousePosition: 3006,
  ManiacShowStringPicture: 3007,
  ManiacGetPictureInfo: 3008,
  ManiacControlBattle: 3009,
  ManiacControlAtbGauge: 3010,
  ManiacChangeBattleCommandEx: 3011,
  ManiacGetBattleInfo: 3012,
  ManiacControlVarArray: 3013,
  ManiacKeyInputProcEx: 3014,
  ManiacRewriteMap: 3015,
  ManiacControlGlobalSave: 3016,
  ManiacChangePictureId: 3017,
  ManiacSetGameOption: 3018,
  ManiacCallCommand: 3019,
  ManiacControlStrings: 3020,
  ManiacGetGameInfo: 3021,
  ManiacEditPicture: 3025,
  ManiacWritePicture: 3026,
  ManiacAddMoveRoute: 3027,
  ManiacEditTile: 3028,
  ManiacControlTextProcessing: 3029,
  ManiacZoom: 3032
};
var MoveCommandCode = {
  moveUp: 0,
  moveRight: 1,
  moveDown: 2,
  moveLeft: 3,
  moveUpright: 4,
  moveDownright: 5,
  moveDownleft: 6,
  moveUpleft: 7,
  moveRandom: 8,
  moveTowardsHero: 9,
  moveAwayFromHero: 10,
  moveForward: 11,
  faceUp: 12,
  faceRight: 13,
  faceDown: 14,
  faceLeft: 15,
  turn90DegreeRight: 16,
  turn90DegreeLeft: 17,
  turn180Degree: 18,
  turn90DegreeRandom: 19,
  faceRandomDirection: 20,
  faceHero: 21,
  faceAwayFromHero: 22,
  wait: 23,
  beginJump: 24,
  endJump: 25,
  lockFacing: 26,
  unlockFacing: 27,
  increaseMovementSpeed: 28,
  decreaseMovementSpeed: 29,
  increaseMovementFrequence: 30,
  decreaseMovementFrequence: 31,
  switchOn: 32,
  switchOff: 33,
  changeGraphic: 34,
  playSoundEffect: 35,
  walkEverywhereOn: 36,
  walkEverywhereOff: 37,
  stopAnimation: 38,
  startAnimation: 39,
  increaseTransp: 40,
  decreaseTransp: 41
};
var TreeMapMapType = {
  root: 0,
  map: 1,
  area: 2
};
function resolveDefault(field, engine) {
  const declaredDefault = field.default;
  if (declaredDefault !== void 0) {
    if (typeof declaredDefault === "object" && !Array.isArray(declaredDefault)) {
      if (!("2k" in declaredDefault)) return { ...declaredDefault };
      const value = declaredDefault[engine];
      return Array.isArray(value) ? [...value] : value;
    }
    return Array.isArray(declaredDefault) ? [...declaredDefault] : declaredDefault;
  }
  switch (field.codec.kind) {
    case "scalar":
      return field.codec.scalar === "boolean" ? false : 0;
    case "string":
      return "";
    case "vector":
    case "stringVector":
    case "berIntList":
    case "dbBitArray":
    case "array":
    case "eventCommands":
    case "moveCommands":
      return [];
    case "flags":
      return defaultFlags(field.codec.flagSet);
    case "record":
    case "rawField":
      return defaultRecord(field.codec.record, engine);
    case "databaseVersion":
      return 0;
    case "emptyBlock":
      return;
  }
}
function defaultFlags(flagSetName) {
  const flags = {};
  for (const bit of FLAG_SETS[flagSetName]) flags[bit.key] = false;
  return flags;
}
function defaultRecord(recordName, engine) {
  const record = {};
  for (const field of RECORD_DESCRIPTORS[recordName].fields) {
    if (field.codec.kind === "emptyBlock") continue;
    record[field.key] = resolveDefault(field, engine);
  }
  return record;
}
function isDefaultFieldValue(codec, value, defaultValue) {
  if (codec.kind === "scalar" && codec.scalar === "double") return Object.is(value, defaultValue);
  return deepEquals(value, defaultValue);
}
function deepEquals(left, right) {
  if (left === right) return true;
  if (Array.isArray(left) && Array.isArray(right)) return left.length === right.length && left.every((element, index) => deepEquals(element, right[index]));
  if (typeof left === "object" && typeof right === "object" && left !== null && right !== null) {
    const keys = /* @__PURE__ */ new Set([...Object.keys(left), ...Object.keys(right)]);
    for (const key of keys) if (!deepEquals(left[key], right[key])) return false;
    return true;
  }
  return false;
}
var ByteReader = class {
  constructor(bytes) {
    this.offset = 0;
    this.bytes = bytes;
    this.view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  }
  get isAtEnd() {
    return this.offset >= this.bytes.length;
  }
  ensure(byteCount) {
    if (this.offset + byteCount > this.bytes.length) throw new LcfError("Unexpected end of data", { offset: this.offset });
  }
  peekByte() {
    this.ensure(1);
    return this.bytes[this.offset];
  }
  readByte() {
    this.ensure(1);
    return this.bytes[this.offset++];
  }
  readInt8() {
    this.ensure(1);
    return this.view.getInt8(this.offset++);
  }
  readInt16() {
    this.ensure(2);
    const value = this.view.getInt16(this.offset, true);
    this.offset += 2;
    return value;
  }
  readInt32() {
    this.ensure(4);
    const value = this.view.getInt32(this.offset, true);
    this.offset += 4;
    return value;
  }
  readUint32() {
    this.ensure(4);
    const value = this.view.getUint32(this.offset, true);
    this.offset += 4;
    return value;
  }
  readDouble() {
    this.ensure(8);
    const value = this.view.getFloat64(this.offset, true);
    this.offset += 8;
    return value;
  }
  readBytes(byteCount) {
    this.ensure(byteCount);
    const bytes = this.bytes.slice(this.offset, this.offset + byteCount);
    this.offset += byteCount;
    return bytes;
  }
  skip(byteCount) {
    this.ensure(byteCount);
    this.offset += byteCount;
  }
  /** Reads a BER integer as an unsigned 32-bit value: chunk IDs, byte lengths, element counts. */
  readBerUnsigned() {
    let value = 0;
    for (let index = 0; index < 5; index++) {
      const byte = this.readByte();
      value = value * 128 + (byte & 127);
      if ((byte & 128) === 0) {
        if (value > 4294967295) throw new LcfError("BER integer exceeds 32 bits", { offset: this.offset });
        return value;
      }
    }
    throw new LcfError("BER integer exceeds 32 bits", { offset: this.offset });
  }
  /** Reads a BER integer reinterpreted as a signed 32-bit value (scalar Int32 fields). */
  readBer() {
    return this.readBerUnsigned() | 0;
  }
  /**
  * Reads the wide BER integer fronting every string-vector entry: either a byte
  * length or a gap marker counting down from 2^35. Five groups cover both, and
  * 35 bits stay float-exact; liblcf's `ReadUInt64` accepts ten groups and
  * yields 0 past that rather than failing.
  */
  readBerUnsigned64() {
    let value = 0;
    for (let index = 0; index < 5; index++) {
      const byte = this.readByte();
      value = value * 128 + (byte & 127);
      if ((byte & 128) === 0) return value;
    }
    throw new LcfError("BER integer exceeds 35 bits", { offset: this.offset });
  }
};
function* readChunkStream(reader, terminator = "id-zero") {
  while (true) {
    if (reader.isAtEnd) {
      if (terminator === "end-of-data") return;
      throw new LcfError("Chunk stream ended without a terminator", { offset: reader.offset });
    }
    const id = reader.readBerUnsigned();
    if (id === 0) {
      if (terminator === "id-zero") return;
      throw new LcfError("Unexpected chunk terminator in an end-of-data stream", { offset: reader.offset });
    }
    const length = reader.readBerUnsigned();
    yield {
      id,
      bytes: reader.readBytes(length)
    };
  }
}
var ByteWriter = class {
  constructor() {
    this.buffer = /* @__PURE__ */ new Uint8Array(1024);
    this.byteLength = 0;
    this.scratchView = /* @__PURE__ */ new DataView(/* @__PURE__ */ new ArrayBuffer(8));
  }
  reserve(extraByteCount) {
    const required = this.byteLength + extraByteCount;
    if (required <= this.buffer.length) return;
    let capacity = this.buffer.length * 2;
    while (capacity < required) capacity *= 2;
    const grown = new Uint8Array(capacity);
    grown.set(this.buffer.subarray(0, this.byteLength));
    this.buffer = grown;
  }
  writeByte(value) {
    this.reserve(1);
    this.buffer[this.byteLength++] = value;
  }
  writeBytes(bytes) {
    this.reserve(bytes.length);
    this.buffer.set(bytes, this.byteLength);
    this.byteLength += bytes.length;
  }
  writeInt16(value) {
    this.reserve(2);
    this.buffer[this.byteLength++] = value & 255;
    this.buffer[this.byteLength++] = value >> 8 & 255;
  }
  /** Writes a 4-byte little-endian word; two's complement covers Int32 and UInt32 alike. */
  writeUint32(value) {
    this.reserve(4);
    this.buffer[this.byteLength++] = value & 255;
    this.buffer[this.byteLength++] = value >> 8 & 255;
    this.buffer[this.byteLength++] = value >> 16 & 255;
    this.buffer[this.byteLength++] = value >> 24 & 255;
  }
  writeDouble(value) {
    this.scratchView.setFloat64(0, value, true);
    this.reserve(8);
    for (let index = 0; index < 8; index++) this.buffer[this.byteLength++] = this.scratchView.getUint8(index);
  }
  /** Writes a BER integer; negative values take their unsigned 32-bit form. */
  writeBer(value) {
    this.writeBerUnsigned64(value >>> 0);
  }
  /** Writes a BER integer of any width; only string-vector gap markers exceed 32 bits. */
  writeBerUnsigned64(value) {
    if (value < 128) {
      this.writeByte(value);
      return;
    }
    const groups = [];
    let remaining = value;
    while (remaining > 0) {
      groups.push(remaining % 128);
      remaining = Math.floor(remaining / 128);
    }
    for (let index = groups.length - 1; index >= 1; index--) this.writeByte(groups[index] | 128);
    this.writeByte(groups[0]);
  }
  toBytes() {
    return this.buffer.slice(0, this.byteLength);
  }
};
var EMPTY_PAYLOAD = /* @__PURE__ */ new Uint8Array(0);
var TERMS_2K3_OMITTED_CHUNK_IDS = /* @__PURE__ */ new Set([1, 3]);
var RAW_SCALAR_CODECS = {
  uint8: {
    byteWidth: 1,
    read: (reader) => reader.readByte(),
    write: (writer, value) => writer.writeByte(value)
  },
  int16: {
    byteWidth: 2,
    read: (reader) => reader.readInt16(),
    write: (writer, value) => writer.writeInt16(value)
  },
  uint32: {
    byteWidth: 4,
    read: (reader) => reader.readUint32(),
    write: (writer, value) => writer.writeUint32(value)
  },
  double: {
    byteWidth: 8,
    read: (reader) => reader.readDouble(),
    write: (writer, value) => writer.writeDouble(value)
  }
};
var VECTOR_ELEMENT_CODECS = {
  boolean: {
    byteWidth: 1,
    read: (reader) => reader.readByte() > 0,
    write: (writer, value) => writer.writeByte(value ? 1 : 0)
  },
  uint8: {
    byteWidth: 1,
    read: (reader) => reader.readByte(),
    write: (writer, value) => writer.writeByte(value & 255)
  },
  int16: {
    byteWidth: 2,
    read: (reader) => reader.readInt16(),
    write: (writer, value) => writer.writeInt16(value)
  },
  int32: {
    byteWidth: 4,
    read: (reader) => reader.readInt32(),
    write: (writer, value) => writer.writeUint32(value)
  },
  uint32: {
    byteWidth: 4,
    read: (reader) => reader.readUint32(),
    write: (writer, value) => writer.writeUint32(value)
  }
};
var scalarRawLayoutByRecord = /* @__PURE__ */ new Map();
function scalarRawLayout(recordName) {
  let layout = scalarRawLayoutByRecord.get(recordName);
  if (layout === void 0) {
    const slots = [];
    let byteLength = 0;
    for (const field of RECORD_DESCRIPTORS[recordName].fields) {
      const scalar = field.codec.kind === "scalar" && field.codec.scalar in RAW_SCALAR_CODECS ? field.codec.scalar : void 0;
      if (scalar === void 0) throw new LcfError(`Raw record ${recordName} field ${field.key} is not a fixed-width scalar`);
      slots.push({
        key: field.key,
        scalar
      });
      byteLength += RAW_SCALAR_CODECS[scalar].byteWidth;
    }
    layout = {
      slots,
      byteLength
    };
    scalarRawLayoutByRecord.set(recordName, layout);
  }
  return layout;
}
var PARAMETERS_SERIES_KEYS = RECORD_DESCRIPTORS.Parameters.fields.map((field) => field.key);
var PARAMETERS_STRIDE = PARAMETERS_SERIES_KEYS.length * VECTOR_ELEMENT_CODECS.int16.byteWidth;
var chunkOwnersByRecord = /* @__PURE__ */ new Map();
function chunkOwners(recordName) {
  let owners = chunkOwnersByRecord.get(recordName);
  if (owners === void 0) {
    owners = /* @__PURE__ */ new Map();
    for (const field of RECORD_DESCRIPTORS[recordName].fields) {
      if (field.id !== void 0) owners.set(field.id, {
        field,
        isSizeChunk: false
      });
      if (field.sizeId !== void 0) owners.set(field.sizeId, {
        field,
        isSizeChunk: true
      });
    }
    chunkOwnersByRecord.set(recordName, owners);
  }
  return owners;
}
var emissionRanksByRecord = /* @__PURE__ */ new Map();
function chunkEmissionRanks(recordName) {
  let ranks = emissionRanksByRecord.get(recordName);
  if (ranks === void 0) {
    ranks = /* @__PURE__ */ new Map();
    for (const field of RECORD_DESCRIPTORS[recordName].fields) {
      if (field.sizeId !== void 0) ranks.set(field.sizeId, ranks.size);
      if (field.id !== void 0) ranks.set(field.id, ranks.size);
    }
    emissionRanksByRecord.set(recordName, ranks);
  }
  return ranks;
}
function decodeChunkStream(recordName, reader, context, path, isEndOfDataTerminated = false) {
  const descriptor = RECORD_DESCRIPTORS[recordName];
  const owners = chunkOwners(recordName);
  const decodedFields = {};
  const unknownChunks = [];
  const anchorPendingUnknownChunks = (chunkId) => {
    for (let index = unknownChunks.length - 1; index >= 0 && unknownChunks[index].beforeId === void 0; index--) unknownChunks[index].beforeId = chunkId;
  };
  inPath(path, () => {
    const terminator = isEndOfDataTerminated ? "end-of-data" : "id-zero";
    for (const chunk of readChunkStream(reader, terminator)) {
      const owner = owners.get(chunk.id);
      if (owner === void 0) {
        unknownChunks.push({
          id: chunk.id,
          bytes: chunk.bytes
        });
        continue;
      }
      if (owner.field.codec.kind === "databaseVersion" && context.engine === "2k" && chunk.bytes.length === 1 && chunk.bytes[0] === 0) {
        unknownChunks.push({
          id: chunk.id,
          bytes: chunk.bytes
        });
        continue;
      }
      anchorPendingUnknownChunks(chunk.id);
      if (owner.isSizeChunk || owner.field.codec.kind === "emptyBlock") continue;
      const field = owner.field;
      const fieldPath = `${path}.${field.key}`;
      const chunkReader = new ByteReader(chunk.bytes);
      decodedFields[field.key] = inPath(fieldPath, () => decodeFieldPayload(field, chunk.bytes.length, chunkReader, context, fieldPath));
      if (!chunkReader.isAtEnd) throw new LcfError(`Chunk declared ${chunk.bytes.length} bytes but ${chunkReader.offset} were consumed`, {
        path: fieldPath,
        offset: chunkReader.offset
      });
    }
  });
  const record = {};
  for (const field of descriptor.fields) {
    if (field.codec.kind === "emptyBlock") continue;
    record[field.key] = field.key in decodedFields ? decodedFields[field.key] : resolveDefault(field, context.engine);
  }
  if (unknownChunks.length > 0) record._unknown = unknownChunks;
  return record;
}
function decodeFieldPayload(field, byteLength, reader, context, path) {
  const codec = field.codec;
  switch (codec.kind) {
    case "scalar":
      switch (codec.scalar) {
        case "berInt":
          return reader.readBer();
        case "boolean":
          return reader.readBer() > 0;
        case "int8":
          return reader.readInt8();
        case "uint8":
          return reader.readByte();
        case "int16":
          return reader.readInt16();
        case "uint32":
          return reader.readUint32();
        case "double":
          return reader.readDouble();
      }
      break;
    case "string":
      return context.transcoder.decode(reader.readBytes(byteLength));
    case "vector":
      return decodeVector(codec.element, byteLength, reader, path);
    case "stringVector":
      return decodeStringVector(byteLength, reader, context);
    case "dbBitArray":
      return Array.from(reader.readBytes(byteLength), (byte) => byte > 0);
    case "flags":
      return decodeFlags(codec.flagSet, reader.readBytes(byteLength));
    case "record":
      return decodeChunkStream(codec.record, reader, context, path);
    case "rawField":
      return decodeRawField(codec.record, byteLength, reader, path);
    case "array":
      return decodeArray(codec.record, reader, context, path);
    case "eventCommands":
      return decodeEventCommands(byteLength, reader, context, path);
    case "moveCommands":
      return decodeMoveCommands(byteLength, reader, context);
    case "databaseVersion":
      return byteLength === 0 ? 0 : reader.readBer();
  }
  throw new LcfError(`Codec ${codec.kind} cannot appear as a chunk payload`, { path });
}
function decodeVector(element, byteLength, reader, path) {
  const codec = VECTOR_ELEMENT_CODECS[element];
  if (byteLength % codec.byteWidth !== 0) throw new LcfError(`Vector payload of ${byteLength} bytes is not a multiple of the ${codec.byteWidth}-byte element size`, {
    path,
    offset: reader.offset
  });
  const elements = [];
  for (let index = 0; index < byteLength / codec.byteWidth; index++) elements.push(codec.read(reader));
  return elements;
}
var STRING_VECTOR_GAP_BASE = 34359738368;
function decodeStringVector(byteLength, reader, context) {
  const end = reader.offset + byteLength;
  const strings = [];
  while (reader.offset < end) {
    const sizeOrGapMarker = reader.readBerUnsigned64();
    if (sizeOrGapMarker > 4294967295) {
      const gapEnd = strings.length + (STRING_VECTOR_GAP_BASE - sizeOrGapMarker);
      while (strings.length < gapEnd) strings.push("");
    } else strings.push(context.transcoder.decode(reader.readBytes(sizeOrGapMarker)));
  }
  return strings;
}
function decodeFlags(flagSetName, bytes) {
  const flags = {};
  FLAG_SETS[flagSetName].forEach((bit, index) => {
    const byte = bytes[index >> 3];
    flags[bit.key] = byte === void 0 ? false : (byte >> (index & 7) & 1) === 1;
  });
  return flags;
}
function decodeArray(recordName, reader, context, path) {
  const elementCount = reader.readBerUnsigned();
  const elements = [];
  for (let index = 0; index < elementCount; index++) {
    const id = reader.readBerUnsigned();
    elements.push({
      id,
      ...decodeChunkStream(recordName, reader, context, `${path}[${index}]`)
    });
  }
  return elements;
}
function decodeRawField(recordName, byteLength, reader, path) {
  if (recordName === "Parameters") {
    if (byteLength % PARAMETERS_STRIDE !== 0) throw new LcfError(`Parameters payload of ${byteLength} bytes is not a multiple of ${PARAMETERS_STRIDE}`, {
      path,
      offset: reader.offset
    });
    const elementCount = byteLength / PARAMETERS_STRIDE;
    const record2 = {};
    for (const key of PARAMETERS_SERIES_KEYS) {
      const series = [];
      for (let index = 0; index < elementCount; index++) series.push(reader.readInt16());
      record2[key] = series;
    }
    return record2;
  }
  const layout = scalarRawLayout(recordName);
  if (byteLength !== layout.byteLength) throw new LcfError(`${recordName} payload must be ${layout.byteLength} bytes, got ${byteLength}`, {
    path,
    offset: reader.offset
  });
  const record = {};
  for (const slot of layout.slots) record[slot.key] = RAW_SCALAR_CODECS[slot.scalar].read(reader);
  return record;
}
function decodeEventCommands(byteLength, reader, context, path) {
  const end = reader.offset + byteLength;
  const commands = [];
  while (reader.offset < end && reader.peekByte() !== 0) commands.push({
    code: reader.readBer(),
    indent: reader.readBer(),
    string: context.transcoder.decode(reader.readBytes(reader.readBerUnsigned())),
    parameters: Array.from({ length: reader.readBerUnsigned() }, () => reader.readBer())
  });
  for (let index = 0; index < 4; index++) if (reader.readByte() !== 0) throw new LcfError("Event command list does not end in four zero bytes", {
    path,
    offset: reader.offset
  });
  return commands;
}
function decodeMoveCommands(byteLength, reader, context) {
  const end = reader.offset + byteLength;
  const commands = [];
  while (reader.offset < end) commands.push(decodeMoveCommand(reader, context));
  return commands;
}
function decodeMoveCommand(reader, context) {
  const commandId = reader.readBer();
  let parameterString = "";
  let parameterA = 0;
  let parameterB = 0;
  let parameterC = 0;
  switch (commandId) {
    case MoveCommandCode.switchOn:
    case MoveCommandCode.switchOff:
      parameterA = reader.readBer();
      break;
    case MoveCommandCode.changeGraphic:
      parameterString = context.transcoder.decode(reader.readBytes(reader.readBerUnsigned()));
      parameterA = reader.readBer();
      break;
    case MoveCommandCode.playSoundEffect:
      parameterString = context.transcoder.decode(reader.readBytes(reader.readBerUnsigned()));
      parameterA = reader.readBer();
      parameterB = reader.readBer();
      parameterC = reader.readBer();
  }
  return {
    commandId,
    parameterString,
    parameterA,
    parameterB,
    parameterC
  };
}
function decodeTreeMap$1(reader, context, path) {
  const maps = decodeArray("MapInfo", reader, context, `${path}.maps`);
  const treeOrder = [];
  const treeOrderCount = reader.readBerUnsigned();
  for (let index = 0; index < treeOrderCount; index++) treeOrder.push(reader.readBer());
  return {
    maps,
    treeOrder,
    activeNode: reader.readBer(),
    start: decodeChunkStream("Start", reader, context, `${path}.start`)
  };
}
function encodeChunkStream(recordName, record, writer, context, path, hasTerminator) {
  const descriptor = RECORD_DESCRIPTORS[recordName];
  const emissionRanks = chunkEmissionRanks(recordName);
  const unknownChunks = record._unknown ?? [];
  let unknownIndex = 0;
  const anchorRank = (chunk) => chunk.beforeId === void 0 ? Number.POSITIVE_INFINITY : emissionRanks.get(chunk.beforeId) ?? Number.POSITIVE_INFINITY;
  const flushUnknownChunksThrough = (rank) => {
    while (unknownIndex < unknownChunks.length && anchorRank(unknownChunks[unknownIndex]) <= rank) {
      const chunk = unknownChunks[unknownIndex++];
      writer.writeBer(chunk.id);
      writer.writeBer(chunk.bytes.length);
      writer.writeBytes(chunk.bytes);
    }
  };
  const writeChunk = (chunkId, payload) => {
    flushUnknownChunksThrough(emissionRanks.get(chunkId));
    writer.writeBer(chunkId);
    writer.writeBer(payload.length);
    writer.writeBytes(payload);
  };
  for (const field of descriptor.fields) {
    let fieldContext = context;
    if (field.is2k3Only && context.engine === "2k") {
      if (field.codec.kind === "emptyBlock") continue;
      const declaredDefault = resolveDefault(field, context.engine);
      const heldValue = record[field.key] ?? declaredDefault;
      if (isDefaultFieldValue(field.codec, heldValue, declaredDefault)) continue;
      if (field.codec.kind === "flags") fieldContext = {
        ...context,
        engine: "2k3"
      };
    }
    const fieldPath = `${path}.${field.key}`;
    if (field.codec.kind === "emptyBlock") {
      if (field.isPersistedIfDefault === true) writeChunk(field.id, EMPTY_PAYLOAD);
      continue;
    }
    const defaultValue = resolveDefault(field, context.engine);
    const value = record[field.key] ?? defaultValue;
    const isDefaultValue = isDefaultFieldValue(field.codec, value, defaultValue);
    const isForcedOmitWhenDefault = recordName === "Terms" && context.engine === "2k3" && TERMS_2K3_OMITTED_CHUNK_IDS.has(field.id);
    const isForcedPersistWhenDefault = field.codec.kind === "databaseVersion" && context.engine === "2k3";
    const shouldWriteData = isForcedOmitWhenDefault ? !isDefaultValue : isForcedPersistWhenDefault || field.isPersistedIfDefault === true || !isDefaultValue;
    const shouldWriteSize = field.sizeId !== void 0 && (field.isSizePersistedIfDefault === true || !isDefaultValue);
    let payload;
    if (shouldWriteData || shouldWriteSize && field.sizeKind === "byteLength") payload = inPath(fieldPath, () => encodeFieldPayload(field, value, fieldContext, fieldPath));
    if (shouldWriteSize) {
      const sizeValue = field.sizeKind === "elementCount" ? value.length : payload.length;
      const sizePayload = new ByteWriter();
      sizePayload.writeBer(sizeValue);
      writeChunk(field.sizeId, sizePayload.toBytes());
    }
    if (shouldWriteData) writeChunk(field.id, payload);
  }
  flushUnknownChunksThrough(Number.POSITIVE_INFINITY);
  if (hasTerminator) writer.writeByte(0);
}
function encodeFieldPayload(field, value, context, path) {
  const writer = new ByteWriter();
  const codec = field.codec;
  switch (codec.kind) {
    case "scalar":
      switch (codec.scalar) {
        case "berInt":
          writer.writeBer(value);
          break;
        case "boolean":
          writer.writeByte(value ? 1 : 0);
          break;
        case "int8":
        case "uint8":
          writer.writeByte(value & 255);
          break;
        case "int16":
          writer.writeInt16(value);
          break;
        case "uint32":
          writer.writeUint32(value);
          break;
        case "double":
          writer.writeDouble(value);
      }
      break;
    case "string":
      writer.writeBytes(context.transcoder.encode(value));
      break;
    case "vector":
      encodeVector(codec.element, value, writer);
      break;
    case "stringVector":
      encodeStringVector(value, writer, context);
      break;
    case "dbBitArray":
      for (const flag of value) writer.writeByte(flag ? 1 : 0);
      break;
    case "flags":
      encodeFlags(codec.flagSet, value, context.engine, writer);
      break;
    case "record":
      encodeChunkStream(codec.record, value, writer, context, path, true);
      break;
    case "rawField":
      encodeRawField(codec.record, value, writer, path);
      break;
    case "array":
      encodeArray(codec.record, value, writer, context, path);
      break;
    case "eventCommands":
      encodeEventCommands(value, writer, context, path);
      break;
    case "moveCommands":
      for (const command of value) encodeMoveCommand(command, writer, context);
      break;
    case "databaseVersion":
      if (value !== 0) writer.writeBer(value);
      break;
    case "berIntList":
    case "emptyBlock":
      throw new LcfError(`Codec ${codec.kind} cannot be encoded as a plain chunk payload`, { path });
  }
  return writer.toBytes();
}
function encodeVector(element, elements, writer) {
  const codec = VECTOR_ELEMENT_CODECS[element];
  for (const value of elements) codec.write(writer, value);
}
function encodeStringVector(strings, writer, context) {
  let gapLength = 0;
  for (const value of strings) {
    if (value === "") {
      gapLength++;
      continue;
    }
    if (gapLength > 0) {
      writer.writeBerUnsigned64(STRING_VECTOR_GAP_BASE - gapLength);
      gapLength = 0;
    }
    const stringBytes = context.transcoder.encode(value);
    writer.writeBer(stringBytes.length);
    writer.writeBytes(stringBytes);
  }
}
function encodeFlags(flagSetName, flags, engine, writer) {
  const activeBits = FLAG_SETS[flagSetName].filter((bit) => engine === "2k3" || bit.is2k3Only !== true);
  const bytes = new Uint8Array(Math.ceil(activeBits.length / 8));
  activeBits.forEach((bit, index) => {
    if (flags[bit.key] === true) bytes[index >> 3] |= 1 << (index & 7);
  });
  writer.writeBytes(bytes);
}
function encodeArray(recordName, elements, writer, context, path) {
  writer.writeBer(elements.length);
  elements.forEach((element, index) => {
    const elementPath = `${path}[${index}]`;
    const id = element.id;
    if (typeof id !== "number") throw new LcfError("Array element is missing its numeric id", { path: elementPath });
    writer.writeBer(id);
    encodeChunkStream(recordName, element, writer, context, elementPath, true);
  });
}
function encodeRawField(recordName, record, writer, path) {
  if (recordName === "Parameters") {
    const seriesLength = record[PARAMETERS_SERIES_KEYS[0]].length;
    for (const key of PARAMETERS_SERIES_KEYS) {
      const series = record[key];
      if (series.length !== seriesLength) throw new LcfError(`Parameters series ${key} has ${series.length} entries, expected ${seriesLength}`, { path });
      for (const value of series) writer.writeInt16(value);
    }
    return;
  }
  for (const slot of scalarRawLayout(recordName).slots) RAW_SCALAR_CODECS[slot.scalar].write(writer, record[slot.key]);
}
function encodeEventCommands(commands, writer, context, path) {
  commands.forEach((command, index) => {
    if (command.code === 0) throw new LcfError("Event command code 0 is reserved as the list terminator", { path: `${path}[${index}]` });
    writer.writeBer(command.code);
    writer.writeBer(command.indent);
    const stringBytes = context.transcoder.encode(command.string);
    writer.writeBer(stringBytes.length);
    writer.writeBytes(stringBytes);
    const parameters = command.parameters;
    writer.writeBer(parameters.length);
    for (const parameter of parameters) writer.writeBer(parameter);
  });
  for (let index = 0; index < 4; index++) writer.writeByte(0);
}
function encodeMoveCommand(command, writer, context) {
  const commandId = command.commandId;
  writer.writeBer(commandId);
  switch (commandId) {
    case MoveCommandCode.switchOn:
    case MoveCommandCode.switchOff:
      writer.writeBer(command.parameterA);
      break;
    case MoveCommandCode.changeGraphic: {
      const stringBytes = context.transcoder.encode(command.parameterString);
      writer.writeBer(stringBytes.length);
      writer.writeBytes(stringBytes);
      writer.writeBer(command.parameterA);
      break;
    }
    case MoveCommandCode.playSoundEffect: {
      const stringBytes = context.transcoder.encode(command.parameterString);
      writer.writeBer(stringBytes.length);
      writer.writeBytes(stringBytes);
      writer.writeBer(command.parameterA);
      writer.writeBer(command.parameterB);
      writer.writeBer(command.parameterC);
      break;
    }
  }
}
function encodeTreeMap$1(record, writer, context, path) {
  encodeArray("MapInfo", record.maps, writer, context, `${path}.maps`);
  const treeOrder = record.treeOrder;
  writer.writeBer(treeOrder.length);
  for (const node of treeOrder) writer.writeBer(node);
  writer.writeBer(record.activeNode);
  encodeChunkStream("Start", record.start, writer, context, `${path}.start`, true);
}
var latin1Transcoder = {
  decode(bytes) {
    let text = "";
    for (const byte of bytes) text += String.fromCharCode(byte);
    return text;
  },
  encode(text) {
    const bytes = new Uint8Array(text.length);
    for (let index = 0; index < text.length; index++) {
      const codePoint = text.charCodeAt(index);
      if (codePoint > 255) throw new LcfError(`Character ${JSON.stringify(text[index])} is outside the byte range; supply a transcoder for this encoding`);
      bytes[index] = codePoint;
    }
    return bytes;
  }
};
var LCF_FORMATS = {
  lmu: {
    kind: "lmu",
    recordName: "MapUnit",
    magic: "LcfMapUnit",
    isHeaderPreserving: true,
    decodeBody: (reader, context) => decodeChunkStream("MapUnit", reader, context, "MapUnit"),
    encodeBody: (record, writer, context) => encodeChunkStream("MapUnit", record, writer, context, "MapUnit", true)
  },
  ldb: {
    kind: "ldb",
    recordName: "Database",
    magic: "LcfDataBase",
    isHeaderPreserving: true,
    decodeBody: (reader, context) => decodeChunkStream("Database", reader, context, "Database", true),
    encodeBody: (record, writer, context) => encodeChunkStream("Database", record, writer, context, "Database", false)
  },
  lmt: {
    kind: "lmt",
    recordName: "TreeMap",
    magic: "LcfMapTree",
    isHeaderPreserving: true,
    decodeBody: (reader, context) => decodeTreeMap$1(reader, context, "TreeMap"),
    encodeBody: (record, writer, context) => encodeTreeMap$1(record, writer, context, "TreeMap")
  },
  lsd: {
    kind: "lsd",
    recordName: "Save",
    magic: "LcfSaveData",
    isHeaderPreserving: false,
    decodeBody: (reader, context) => decodeChunkStream("Save", reader, context, "Save", true),
    encodeBody: (record, writer, context) => encodeChunkStream("Save", record, writer, context, "Save", false)
  }
};
function createContext(options) {
  return {
    engine: options.engine,
    transcoder: options.transcoder ?? latin1Transcoder
  };
}
function readHeader(reader, magic, options) {
  const length = reader.readBerUnsigned();
  if (length !== magic.length) throw new LcfError(`Not a ${magic} file`, { offset: 0 });
  const text = String.fromCharCode(...reader.readBytes(length));
  if (text === magic) return void 0;
  options.onWarning?.(`Header "${text}" does not match "${magic}" \u2013 the file may not be valid`);
  return text;
}
function writeHeader(writer, header) {
  writer.writeBer(header.length);
  for (let index = 0; index < header.length; index++) writer.writeByte(header.charCodeAt(index) & 255);
}
function decodeLcfFile(bytes, format, options) {
  const reader = new ByteReader(bytes);
  const header = readHeader(reader, format.magic, options);
  const record = format.decodeBody(reader, createContext(options));
  if (!reader.isAtEnd) throw new LcfError("Trailing data after the top-level record", {
    path: format.recordName,
    offset: reader.offset
  });
  if (format.isHeaderPreserving && header !== void 0) record._header = header;
  return record;
}
function encodeLcfFile(record, format, options) {
  const lcfRecord = record;
  const writer = new ByteWriter();
  writeHeader(writer, format.isHeaderPreserving ? lcfRecord._header ?? format.magic : format.magic);
  format.encodeBody(lcfRecord, writer, createContext(options));
  return writer.toBytes();
}
function decodeMapUnit(bytes, options) {
  return decodeLcfFile(bytes, LCF_FORMATS.lmu, options);
}
function encodeMapUnit(mapUnit, options) {
  return encodeLcfFile(mapUnit, LCF_FORMATS.lmu, options);
}
function decodeDatabase(bytes, options) {
  return decodeLcfFile(bytes, LCF_FORMATS.ldb, options);
}
function encodeDatabase(database, options) {
  return encodeLcfFile(database, LCF_FORMATS.ldb, options);
}
function decodeTreeMap(bytes, options) {
  return decodeLcfFile(bytes, LCF_FORMATS.lmt, options);
}
function encodeTreeMap(treeMap, options) {
  return encodeLcfFile(treeMap, LCF_FORMATS.lmt, options);
}

// bridge.mjs
var codecs = {
  ldb: [decodeDatabase, encodeDatabase],
  lmu: [decodeMapUnit, encodeMapUnit],
  lmt: [decodeTreeMap, encodeTreeMap]
};
var fields = {
  actors: { name: "name", title: "term", skillName: "menu" },
  classes: { name: "term" },
  items: { name: "item", description: "description" },
  skills: { name: "skill", description: "description", usingMessage1: "message", usingMessage2: "message" },
  enemies: { name: "enemy" },
  states: {
    name: "term",
    messageActor: "message",
    messageEnemy: "message",
    messageAlready: "message",
    messageAffected: "message",
    messageRecovery: "message"
  }
};
function collect(format, data, warnings) {
  const slots = /* @__PURE__ */ new Map();
  const summaries = [];
  function add(key, kind, record, property) {
    const text = record[property];
    if (typeof text !== "string" || /^ *$/.test(text)) return;
    if (/[\x00-\x1f\x7f]/.test(text)) {
      warnings.add("LCF fields containing control bytes were left unchanged.");
      return;
    }
    if (slots.size >= 2e5 || text.length > 65536) throw Error("LCF text limit exceeded");
    if (slots.has(key)) throw Error("Duplicate LCF text address");
    slots.set(key, { kind, text, set(value) {
      record[property] = value;
    } });
  }
  function commands(prefix, list) {
    const choices = /* @__PURE__ */ new Map();
    for (const [i, cmd] of list.entries()) {
      const key = prefix + "/commands/" + i;
      switch (cmd.code) {
        case EventCommandCode.ShowMessage:
        case EventCommandCode.ShowMessage2:
          add(key, "dialogue", cmd, "string");
          break;
        case EventCommandCode.ChangeHeroName:
          add(key, "name", cmd, "string");
          break;
        case EventCommandCode.ChangeHeroTitle:
          add(key, "term", cmd, "string");
          break;
        case EventCommandCode.ConditionalBranch:
          if (cmd.parameters[0] === 5 && cmd.parameters[2] === 1) {
            add(key, "name", cmd, "string");
            warnings.add("Actor names are compared in event conditions. Keep matching names identical.");
          }
          break;
        case EventCommandCode.ShowChoice:
          if (choices.has(cmd.indent)) throw Error("Missing LCF choice terminator");
          choices.set(cmd.indent, { start: cmd, options: [] });
          break;
        case EventCommandCode.ShowChoiceOption:
          if (cmd.parameters[0] >= 4) break;
          if (!choices.has(cmd.indent)) throw Error("Orphan LCF choice");
          choices.get(cmd.indent).options.push(cmd);
          add(key, "choice", cmd, "string");
          break;
        case EventCommandCode.ShowChoiceEnd: {
          const group = choices.get(cmd.indent);
          if (!group) throw Error("Unmatched LCF choice terminator");
          choices.delete(cmd.indent);
          const { start, options } = group;
          const sep = ["/", ", ", ","].find((s) => options.map((o) => o.string).join(s) === start.string);
          if (sep) summaries.push(() => {
            start.string = options.map((o) => o.string).join(sep);
          });
          else if (start.string) warnings.add("Nonstandard choice summaries were preserved. Review choice labels.");
          break;
        }
        default:
          if (cmd.code === 3007 || cmd.string && cmd.code >= 3e4)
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
  return { slots, summaries };
}
function hasUnknown(value) {
  if (!value || typeof value !== "object" || ArrayBuffer.isView(value)) return false;
  if (Array.isArray(value)) {
    return typeof value[0] === "object" && value.some(hasUnknown);
  }
  return Boolean(value._unknown?.length) || Object.values(value).some(hasUnknown);
}
function handle({ format, engine, bytes, edits }) {
  const [decode, encode] = codecs[format];
  const input = Buffer.from(bytes, "base64");
  const options = { engine };
  const data = decode(input, options);
  if (!input.equals(encode(data, options))) {
    if (edits) throw Error("LCF cannot round-trip byte for byte");
    return { rows: [], warnings: ["Noncanonical LCF was preserved without translation because re-encoding changed bytes."] };
  }
  const warnings = /* @__PURE__ */ new Set();
  const { slots, summaries } = collect(format, data, warnings);
  if (!edits) {
    if (hasUnknown(data)) warnings.add("Unknown LCF chunks were preserved without translation.");
    return { rows: Array.from(slots, ([key, { kind, text }]) => [key, kind, text]), warnings: [...warnings] };
  }
  for (const [key, value] of Object.entries(edits)) {
    const slot = slots.get(key);
    if (!slot || !value || value.length > 65536) throw Error("Invalid LCF replacement");
    slot.set(value);
  }
  for (const update of summaries) update();
  const out = Buffer.from(encode(data, options));
  if (out.length > 32 * 1024 * 1024) throw Error("LCF output too large");
  const restored = decode(out, options);
  const back = collect(format, restored, warnings);
  for (const [key, value] of Object.entries(edits)) {
    if (back.slots.get(key)?.text !== value) throw Error("LCF replacement did not persist");
    back.slots.get(key).set(slots.get(key).text);
  }
  for (const update of back.summaries) update();
  if (!input.equals(encode(restored, options))) throw Error("LCF non-text data changed");
  return { bytes: out.toString("base64") };
}
var lines = (0, import_node_readline.createInterface)({ input: process.stdin, crlfDelay: Infinity });
lines.on("line", (line) => {
  try {
    const result = JSON.stringify(handle(JSON.parse(line)));
    if (result.length > 48 * 1024 * 1024) throw Error("LCF response too large");
    process.stdout.write(result + "\n");
  } catch (error) {
    const message = error.message.replace(/[^ -~]/g, "?").slice(0, 180);
    process.stdout.write(JSON.stringify({ error: message }) + "\n");
  }
});
