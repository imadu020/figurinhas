// Testa o gravador de ZIP do criador (assets/js/zip.js) fora do navegador:
// monta um zip com entradas conhecidas e confere assinatura, CRC e leitura.
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const src = readFileSync(new URL("../assets/js/zip.js", import.meta.url), "utf8");
eval(src);
const { makeZip, crc32 } = globalThis.FigZip;

// CRC32 conhecido: "123456789" -> 0xCBF43926
const enc = new TextEncoder();
const crc = crc32(enc.encode("123456789"));
if (crc !== 0xcbf43926) throw new Error("CRC32 errado: " + crc.toString(16));

const files = [
  { name: "01.webp", data: enc.encode("fake-webp-1") },
  { name: "02.webp", data: new Uint8Array([0, 1, 2, 3, 255, 254]) },
  { name: "pacote.json", data: enc.encode('{"nome":"Teste"}') },
];
const blob = makeZip(files, new Date(2026, 11, 7));
const buf = Buffer.from(await blob.arrayBuffer());
if (buf.readUInt32LE(0) !== 0x04034b50) throw new Error("assinatura local errada");
if (buf.readUInt32LE(buf.length - 22) !== 0x06054b50) throw new Error("assinatura final errada");

const dir = mkdtempSync(join(tmpdir(), "figzip-"));
const zpath = join(dir, "t.zip");
writeFileSync(zpath, buf);
const listing = execFileSync("python3", ["-c", `
import zipfile, sys
z = zipfile.ZipFile("${zpath}")
assert z.namelist() == ["01.webp", "02.webp", "pacote.json"], z.namelist()
assert z.read("01.webp") == b"fake-webp-1"
assert z.read("02.webp") == bytes([0,1,2,3,255,254])
assert z.testzip() is None
print("python zipfile leu tudo certo")
`], { encoding: "utf8" });
console.log("zip.test OK:", listing.trim());
