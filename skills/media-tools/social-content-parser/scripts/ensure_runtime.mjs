#!/usr/bin/env node
// Install the official standalone yt-dlp into scripts/vendor for this skill.
// Usage: node scripts/ensure_runtime.mjs

import { spawn } from 'node:child_process';
import { realpathSync } from 'node:fs';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const RELEASE = 'https://github.com/yt-dlp/yt-dlp/releases/latest/download';
const DEFAULT_VENDOR_DIR = path.join(path.dirname(fileURLToPath(import.meta.url)), 'vendor');

function assetName(platform = process.platform, arch = process.arch) {
  if (platform === 'win32') return 'yt-dlp.exe';
  if (platform === 'darwin') return 'yt-dlp_macos';
  if (platform === 'linux') {
    if (arch === 'arm64') return 'yt-dlp_linux_aarch64';
    if (arch === 'arm') return 'yt-dlp_linux_armv7l';
    return 'yt-dlp_linux';
  }
  return '';
}

function vendorBinaryName(platform = process.platform, arch = process.arch) {
  // Keep tracked macOS scripts/vendor/yt-dlp untouched; isolate Linux/other platforms.
  if (platform === 'darwin') return 'yt-dlp';
  if (platform === 'win32') return 'yt-dlp.exe';
  if (platform === 'linux') return assetName(platform, arch) || 'yt-dlp_linux';
  return `yt-dlp-${platform}-${arch}`;
}

function vendorPath(options = {}) {
  const platform = options.platform ?? process.platform;
  const arch = options.arch ?? process.arch;
  const vendorDir = options.vendorDir ?? process.env.SOCIAL_PARSER_VENDOR_DIR ?? DEFAULT_VENDOR_DIR;
  return path.join(vendorDir, vendorBinaryName(platform, arch));
}

function isTrackedMacosVendorBin(targetPath) {
  return path.resolve(targetPath) === path.resolve(DEFAULT_VENDOR_DIR, 'yt-dlp');
}

function run(command, args) {
  return new Promise((resolve) => {
    const child = spawn(command, args);
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('error', (err) => resolve({ code: 127, stdout, stderr: err.message }));
    child.on('close', (code) => resolve({ code, stdout, stderr }));
  });
}

async function installedVersion(bin) {
  const result = await run(bin, ['--version']);
  if (result.code !== 0) return '';
  return result.stdout.trim();
}

async function download(url, dest, options = {}) {
  const platform = options.platform ?? process.platform;
  const fetchImpl = options.fetchImpl ?? fetch;
  if (platform !== 'darwin' && isTrackedMacosVendorBin(dest)) {
    throw new Error(`refusing to overwrite tracked macOS binary at ${dest} on ${platform}`);
  }
  const response = await fetchImpl(url, {
    redirect: 'follow',
    headers: { 'user-agent': 'social-content-parser' }
  });
  if (!response.ok) {
    throw new Error(`download failed HTTP ${response.status} for ${url}`);
  }
  const bytes = Buffer.from(await response.arrayBuffer());
  if (bytes.length < 100000) {
    throw new Error(`download was only ${bytes.length} bytes, not a yt-dlp binary`);
  }
  const tmpDest = `${dest}.${process.pid}.${Date.now()}.tmp`;
  try {
    await fs.writeFile(tmpDest, bytes);
    if (platform !== 'win32') await fs.chmod(tmpDest, 0o755);
    await fs.rename(tmpDest, dest);
  } catch (err) {
    await fs.rm(tmpDest, { force: true }).catch(() => {});
    throw err;
  }
}

async function ensureRuntime(options = {}) {
  const platform = options.platform ?? process.platform;
  const arch = options.arch ?? process.arch;
  const releaseBase = options.releaseBase ?? process.env.SOCIAL_PARSER_RELEASE_BASE ?? RELEASE;
  const fetchImpl = options.fetchImpl ?? fetch;
  const versionFn = options.versionFn ?? installedVersion;
  const log = options.log ?? console.log;

  log(`node ${process.version}`);
  const bin = vendorPath({ vendorDir: options.vendorDir, platform, arch });
  const existing = await versionFn(bin);
  if (existing) {
    log(`yt-dlp ${existing} at ${bin}`);
    log('Chrome cookies for YouTube and Instagram stay in the local Chrome profile.');
    return { bin, version: existing, downloaded: false };
  }

  const asset = assetName(platform, arch);
  if (!asset) {
    throw new Error(`no standalone yt-dlp build for ${platform}/${arch}`);
  }
  if (platform !== 'darwin' && isTrackedMacosVendorBin(bin)) {
    throw new Error(`refusing to overwrite tracked macOS binary at ${bin} on ${platform}`);
  }
  await fs.mkdir(path.dirname(bin), { recursive: true });
  const url = `${releaseBase}/${asset}`;
  log(`downloading ${url}`);
  await download(url, bin, { fetchImpl, platform });
  const version = await versionFn(bin);
  if (!version) {
    await fs.rm(bin, { force: true });
    throw new Error(`downloaded yt-dlp at ${bin} did not run`);
  }
  log(`yt-dlp ${version} at ${bin}`);
  log('Chrome cookies for YouTube and Instagram stay in the local Chrome profile.');
  return { bin, version, downloaded: true };
}

async function main() {
  await ensureRuntime();
}

function isMain() {
  if (!process.argv[1]) return false;
  const selfPath = fileURLToPath(import.meta.url);
  try {
    return realpathSync(process.argv[1]) === realpathSync(selfPath);
  } catch {
    return path.resolve(process.argv[1]) === selfPath;
  }
}

export {
  assetName,
  vendorBinaryName,
  vendorPath,
  installedVersion,
  download,
  ensureRuntime
};

if (isMain()) {
  main().catch((err) => {
    console.error(err?.message || err);
    process.exit(1);
  });
}
