import fs from "node:fs";
import path from "node:path";
import ts from "typescript";

const targets = [
  "src/App.tsx",
  "src/SkillTree.tsx",
  "src/MissionCenter.tsx",
  "src/LinuxLab.tsx",
  "src/PurpleTeamPanel.tsx",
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

function objectKeys(object) {
  return new Set(
    object.properties
      .filter(ts.isPropertyAssignment)
      .map(propertyName)
      .filter(Boolean),
  );
}

function inspect(node, file) {
  if (ts.isObjectLiteralExpression(node)) {
    const properties = new Map(
      node.properties
        .filter(ts.isPropertyAssignment)
        .map((property) => [propertyName(property), property]),
    );
    const english = properties.get("en")?.initializer;
    const arabic = properties.get("ar")?.initializer;

    if (english && arabic &&
        ts.isObjectLiteralExpression(english) &&
        ts.isObjectLiteralExpression(arabic)) {
      checkedPairs += 1;
      const enKeys = objectKeys(english);
      const arKeys = objectKeys(arabic);
      const missingArabic = [...enKeys].filter((key) => !arKeys.has(key));
      const missingEnglish = [...arKeys].filter((key) => !enKeys.has(key));
      if (missingArabic.length || missingEnglish.length) {
        failures += 1;
        console.error(
          `${file}: locale key mismatch; missing Arabic: [${missingArabic.join(", ")}], missing English: [${missingEnglish.join(", ")}]`,
        );
      }
    }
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
console.log(`Localization structure check passed: ${checkedPairs} Arabic/English dictionary pair(s) have matching keys.`);
