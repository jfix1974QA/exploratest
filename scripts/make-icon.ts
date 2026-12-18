/**
 * Builds assets/exploratest.ico (Windows desktop icon) and assets/exploratest.png from web/public/favicon.svg.
 * Each size is rendered by Chromium and stored as PNG inside the ICO container (supported since Windows Vista).
 * Run: node scripts/make-icon.ts
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { chromium } from '@playwright/test';

export const ICON_SIZES = [16, 24, 32, 48, 64, 128, 256];

/** Packs PNG images into an ICO file. */
export function packIco(images: { size: number; png: Buffer }[]): Buffer {
  const header = Buffer.alloc(6);
  header.writeUInt16LE(0, 0); // reserved
  header.writeUInt16LE(1, 2); // type: icon
  header.writeUInt16LE(images.length, 4);
  const entries: Buffer[] = [];
  let offset = 6 + 16 * images.length;
  for (const { size, png } of images) {
    if (size < 1 || size > 256) throw new Error(`Icon size ${size} is outside 1–256`);
    const e = Buffer.alloc(16);
    e.writeUInt8(size === 256 ? 0 : size, 0); // width (0 means 256)
    e.writeUInt8(size === 256 ? 0 : size, 1); // height
    e.writeUInt8(0, 2); // palette colours
    e.writeUInt8(0, 3); // reserved
    e.writeUInt16LE(1, 4); // colour planes
    e.writeUInt16LE(32, 6); // bits per pixel
    e.writeUInt32LE(png.length, 8);
    e.writeUInt32LE(offset, 12);
    entries.push(e);
    offset += png.length;
  }
  return Buffer.concat([header, ...entries, ...images.map((i) => i.png)]);
}

async function render(svg: string): Promise<{ size: number; png: Buffer }[]> {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ deviceScaleFactor: 1 });
    const out: { size: number; png: Buffer }[] = [];
    for (const size of ICON_SIZES) {
      await page.setViewportSize({ width: size, height: size });
      await page.setContent(
        `<!doctype html><html style="margin:0;padding:0;overflow:hidden"><body style="margin:0;padding:0;background:transparent">${svg.replace('<svg ', `<svg width="${size}" height="${size}" style="display:block;position:absolute;left:0;top:0" `)}</body></html>`,
      );
      out.push({ size, png: await page.screenshot({ omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } }) });
    }
    return out;
  } finally {
    await browser.close();
  }
}

if (import.meta.main) {
  const svg = readFileSync('web/public/favicon.svg', 'utf8');
  const images = await render(svg);
  mkdirSync('assets', { recursive: true });
  writeFileSync('assets/exploratest.ico', packIco(images));
  writeFileSync('assets/exploratest.png', images.find((i) => i.size === 256)!.png);
  console.log(`Wrote assets/exploratest.ico (${ICON_SIZES.join(', ')} px) and assets/exploratest.png`);
}
