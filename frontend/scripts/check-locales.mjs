import fs from "node:fs";
import path from "node:path";
import ts from "typescript";

const targets = [
  "src/App.tsx",
  "src/SkillTree.tsx",
  "src/MissionCenter.tsx",
  "src/LinuxLab.tsx",
  "src/PurpleTeamPanel.tsx",
  "src/TrafficCenter.tsx",
  "src/DetectionCenter.tsx",
];
let checkedPairs = 0;
let failures = 0;

function propertyName(property) {
  if (!property.name) return null;
  if (ts.isIdentifier(property.name) || ts.isStringLiteral(property.name)) {
    return property.name.text;
  }
  return null;
}

function propertiesOf(object) {
  return object.properties.filter(ts.isPropertyAssignment);
}

function objectKeys(object) {
  return new Set(propertiesOf(object).map(propertyName).filter(Boolean));
}

function literalText(initializer) {
  if (ts.isStringLiteral(initializer) || ts.isNoSubstitutionTemplateLiteral(initializer)) {
    return initializer.text;
  }
  return null;
}

function placeholders(value) {
  return [...value.matchAll(/\{([A-Za-z][A-Za-z0-9_]*)\}/g)]
    .map((match) => match[1])
    .sort();
}

function validatePair(arabic, english, file, label) {
  checkedPairs += 1;
  const arKeys = objectKeys(arabic);
  const enKeys = objectKeys(english);
  const missingArabic = [...enKeys].filter((key) => !arKeys.has(key));
  const missingEnglish = [...arKeys].filter((key) => !enKeys.has(key));

  if (missingArabic.length || missingEnglish.length) {
    failures += 1;
    console.error(
      `${file}: ${label} key mismatch; missing Arabic: [${missingArabic.join(", ")}], missing English: [${missingEnglish.join(", ")}]`,
    );
  }

  for (const key of new Set([...arKeys, ...enKeys])) {
    const arProperty = propertiesOf(arabic).find((property) => propertyName(property) === key);
    const enProperty = propertiesOf(english).find((property) => propertyName(property) === key);
    const arValue = arProperty && literalText(arProperty.initializer);
    const enValue = enProperty && literalText(enProperty.initializer);

    if (arValue !== null && arValue !== undefined && !arValue.trim()) {
      failures += 1;
      console.error(`${file}: Arabic value is empty for "${key}".`);
    }
    if (enValue !== null && enValue !== undefined && !enValue.trim()) {
      failures += 1;
      console.error(`${file}: English value is empty for "${key}".`);
    }
    if (arValue !== null && arValue !== undefined &&
        enValue !== null && enValue !== undefined &&
        JSON.stringify(placeholders(arValue)) !== JSON.stringify(placeholders(enValue))) {
      failures += 1;
      console.error(`${file}: placeholder mismatch for "${key}".`);
    }
  }
}

function inspect(node, file) {
  if (ts.isObjectLiteralExpression(node)) {
    const properties = new Map(
      propertiesOf(node).map((property) => [propertyName(property), property]),
    );
    const english = properties.get("en")?.initializer;
    const arabic = properties.get("ar")?.initializer;

    if (english && arabic &&
        ts.isObjectLiteralExpression(english) &&
        ts.isObjectLiteralExpression(arabic)) {
      validatePair(arabic, english, file, "en/ar dictionary");
    }
  }

  if (ts.isConditionalExpression(node) &&
      /\bar\b/.test(node.condition.getText()) &&
      ts.isObjectLiteralExpression(node.whenTrue) &&
      ts.isObjectLiteralExpression(node.whenFalse) &&
      objectKeys(node.whenTrue).size > 0 &&
      objectKeys(node.whenFalse).size > 0) {
    validatePair(node.whenTrue, node.whenFalse, file, "Arabic/English conditional labels");
  }

  ts.forEachChild(node, (child) => inspect(child, file));
}

for (const relative of targets) {
  const absolute = path.resolve(relative);
  if (!fs.existsSync(absolute)) {
    failures += 1;
    console.error(`Missing localization source: ${relative}`);
    continue;
  }
  const source = ts.createSourceFile(
    absolute,
    fs.readFileSync(absolute, "utf8"),
    ts.ScriptTarget.Latest,
    true,
    ts.ScriptKind.TSX,
  );
  inspect(source, relative);
}

if (checkedPairs === 0) {
  failures += 1;
  console.error("No Arabic/English translation dictionaries were checked.");
}

if (failures) {
  console.error(`Localization structure check failed: ${failures} issue(s).`);
  process.exit(1);
}
console.log(`Localization structure check passed: ${checkedPairs} Arabic/English translation pairs have matching keys, non-empty literal values, and matching placeholders where present.`);
