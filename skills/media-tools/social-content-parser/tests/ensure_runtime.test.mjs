import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import {
  assetName,
  download,
  ensureRuntime,
  installedVersion,
  vendorBinaryName,
  vendorPath
} from '../scripts/ensure_runtime.mjs';

const TEST_DIR = path.dirname(fileURLToPath(import.meta.url));
const SCRIPT_PATH = path.resolve(TEST_DIR, '..', 'scripts', 'ensure_runtime.mjs');
const REPO_VENDOR_DIR = path.resolve(TEST_DIR, '..', 'scripts', 'vendor');
const TRACKED_MACOS_BIN = path.join(REPO_VENDOR_DIR, 'yt-dlp');
const REPO_WIN_BIN = path.join(REPO_VENDOR_DIR, 'yt-dlp.exe');

function run(command, args, options = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {
      ...options,
      stdio: ['ignore', 'pipe', 'pipe']
    });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('error', reject);
    child.on('close', (code) => resolve({ code, stdout, stderr }));
  });
}

test('assetName returns expected yt-dlp release asset across platforms', () => {
  assert.equal(assetName('darwin', 'arm64'), 'yt-dlp_macos');
  assert.equal(assetName('win32', 'x64'), 'yt-dlp.exe');
  assert.equal(assetName('linux', 'x64'), 'yt-dlp_linux');
  assert.equal(assetName('linux', 'arm64'), 'yt-dlp_linux_aarch64');
  assert.equal(assetName('linux', 'arm'), 'yt-dlp_linux_armv7l');

  const current = assetName();
  if (process.platform === 'darwin') {
    assert.equal(current, 'yt-dlp_macos');
  } else if (process.platform === 'win32') {
    assert.equal(current, 'yt-dlp.exe');
  } else if (process.platform === 'linux') {
    assert.match(current, /^yt-dlp_linux/);
  }
});

test('vendorPath keeps macOS tracked yt-dlp intact and isolates Windows/Linux binaries', () => {
  assert.equal(vendorBinaryName('darwin', 'arm64'), 'yt-dlp');
  assert.equal(vendorBinaryName('win32', 'x64'), 'yt-dlp.exe');
  assert.equal(vendorBinaryName('linux', 'x64'), 'yt-dlp_linux');
  assert.equal(vendorBinaryName('linux', 'arm64'), 'yt-dlp_linux_aarch64');

  assert.equal(vendorPath({ platform: 'darwin' }), TRACKED_MACOS_BIN);
  assert.equal(vendorPath({ platform: 'win32' }), REPO_WIN_BIN);
  assert.equal(
    vendorPath({ platform: 'linux', arch: 'x64' }),
    path.join(REPO_VENDOR_DIR, 'yt-dlp_linux')
  );
  assert.equal(
    vendorPath(),
    path.join(REPO_VENDOR_DIR, vendorBinaryName(process.platform, process.arch))
  );
});

test('installedVersion handles executable, failing executable, and missing binary', async () => {
  const tempDir = await fs.mkdtemp(path.join(os.tmpdir(), 'ensure-runtime-ver-'));
  try {
    if (process.platform === 'win32') {
      // node.exe supports --version natively without shell wrappers
      const ver = await installedVersion(process.execPath);
      assert.match(ver, /^v\d+\.\d+\.\d+/);
      assert.equal(await installedVersion(path.join(tempDir, 'missing-bin.exe')), '');
    } else {
      const okBin = path.join(tempDir, 'fake-ytdlp-ok.sh');
      await fs.writeFile(okBin, '#!/bin/sh\necho "  2026.10.21  "\n');
      await fs.chmod(okBin, 0o755);
      assert.equal(await installedVersion(okBin), '2026.10.21');

      const failBin = path.join(tempDir, 'fake-ytdlp-fail.sh');
      await fs.writeFile(failBin, '#!/bin/sh\nexit 1\n');
      await fs.chmod(failBin, 0o755);
      assert.equal(await installedVersion(failBin), '');

      assert.equal(await installedVersion(path.join(tempDir, 'missing-bin')), '');
    }
  } finally {
    await fs.rm(tempDir, { recursive: true, force: true });
  }
});

test('download validates HTTP errors, payload size, macOS guard, and writes executable file', async () => {
  const tempDir = await fs.mkdtemp(path.join(os.tmpdir(), 'ensure-runtime-dl-'));
  const server = http.createServer((req, res) => {
    if (req.url === '/not-found') {
      res.writeHead(404);
      res.end('missing');
      return;
    }
    if (req.url === '/too-small') {
      res.writeHead(200);
      res.end('tiny');
      return;
    }
    if (req.url === '/valid') {
      res.writeHead(200);
      res.end(Buffer.alloc(120000, 0x41));
      return;
    }
    res.writeHead(500);
    res.end('unexpected');
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));

  try {
    const { port } = server.address();
    const base = `http://127.0.0.1:${port}`;

    await assert.rejects(
      download(`${base}/not-found`, path.join(tempDir, 'a')),
      /download failed HTTP 404/
    );
    await assert.rejects(
      download(`${base}/too-small`, path.join(tempDir, 'b')),
      /not a yt-dlp binary/
    );
    // Guard: non-darwin download must never overwrite tracked scripts/vendor/yt-dlp
    await assert.rejects(
      download(`${base}/valid`, TRACKED_MACOS_BIN, { platform: 'linux' }),
      /refusing to overwrite tracked macOS binary/
    );

    const dest = path.join(tempDir, 'yt-dlp-downloaded');
    await download(`${base}/valid`, dest);
    const stat = await fs.stat(dest);
    assert.equal(stat.size, 120000);
    if (process.platform !== 'win32') {
      assert.equal(stat.mode & 0o111, 0o111);
    }
  } finally {
    await new Promise((resolve) => server.close(resolve));
    await fs.rm(tempDir, { recursive: true, force: true });
  }
});

test('macOS prebuilt vendor/yt-dlp path stays strictly offline with network blocked', async () => {
  await fs.access(TRACKED_MACOS_BIN);
  const blockedFetch = async () => {
    throw new Error('network disabled in offline test');
  };
  const logs = [];
  const res = await ensureRuntime({
    platform: 'darwin',
    arch: 'arm64',
    fetchImpl: blockedFetch,
    versionFn: process.platform === 'darwin'
      ? installedVersion
      : async (bin) => {
          assert.equal(bin, TRACKED_MACOS_BIN);
          await fs.access(bin);
          return '2026.03.17';
        },
    log: (line) => logs.push(line)
  });
  assert.equal(res.bin, TRACKED_MACOS_BIN);
  assert.equal(res.downloaded, false);
  assert.ok(res.version.length > 0);
  assert.ok(logs.some((l) => l.includes('Chrome cookies for YouTube and Instagram')));
});

test('Windows clean install, cache reuse, download failure recovery, and Linux non-overwrite in temp dir', async () => {
  const tempDir = await fs.mkdtemp(path.join(os.tmpdir(), 'ensure-runtime-win-'));
  let mode = 'http500';
  let requestCount = 0;
  const server = http.createServer((req, res) => {
    requestCount += 1;
    if (mode === 'http500') {
      res.writeHead(500);
      res.end('server error');
      return;
    }
    if (req.url === '/yt-dlp.exe' || req.url === '/yt-dlp_linux') {
      res.writeHead(200);
      res.end(Buffer.alloc(120000, 0x4d));
      return;
    }
    res.writeHead(404);
    res.end('not found');
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));

  try {
    const { port } = server.address();
    const base = `http://127.0.0.1:${port}`;
    const expectedWinBin = path.join(tempDir, 'yt-dlp.exe');
    const logs = [];

    // 1. Download HTTP error leaves no partial file and allows recovery
    await assert.rejects(
      ensureRuntime({
        platform: 'win32',
        arch: 'x64',
        vendorDir: tempDir,
        releaseBase: base,
        versionFn: async () => '',
        log: (l) => logs.push(l)
      }),
      /download failed HTTP 500/
    );
    await assert.rejects(fs.access(expectedWinBin));

    // 2. Downloaded file that fails --version is cleaned up for recovery
    mode = 'ok';
    await assert.rejects(
      ensureRuntime({
        platform: 'win32',
        arch: 'x64',
        vendorDir: tempDir,
        releaseBase: base,
        versionFn: async () => '',
        log: (l) => logs.push(l)
      }),
      /did not run/
    );
    await assert.rejects(fs.access(expectedWinBin));

    // 3. Clean first install succeeds into tempDir
    const first = await ensureRuntime({
      platform: 'win32',
      arch: 'x64',
      vendorDir: tempDir,
      releaseBase: base,
      versionFn: async (bin) => {
        try {
          const st = await fs.stat(bin);
          return st.size >= 100000 ? '2026.10.21' : '';
        } catch {
          return '';
        }
      },
      log: (l) => logs.push(l)
    });
    assert.equal(first.bin, expectedWinBin);
    assert.equal(first.downloaded, true);
    assert.equal(first.version, '2026.10.21');
    const requestsAfterInstall = requestCount;

    // 4. Cache reuse makes zero network calls
    const cached = await ensureRuntime({
      platform: 'win32',
      arch: 'x64',
      vendorDir: tempDir,
      releaseBase: base,
      fetchImpl: async () => {
        throw new Error('network should not be called on cache hit');
      },
      versionFn: async (bin) => {
        await fs.access(bin);
        return '2026.10.21';
      },
      log: (l) => logs.push(l)
    });
    assert.equal(cached.downloaded, false);
    assert.equal(requestCount, requestsAfterInstall);

    // 5. Linux download writes yt-dlp_linux and never overwrites a pre-existing macOS yt-dlp sentinel
    const macSentinel = path.join(tempDir, 'yt-dlp');
    await fs.writeFile(macSentinel, 'MACOS_SENTINEL');
    const linuxRes = await ensureRuntime({
      platform: 'linux',
      arch: 'x64',
      vendorDir: tempDir,
      releaseBase: base,
      versionFn: async (bin) => {
        try {
          const st = await fs.stat(bin);
          return st.size >= 100000 ? '2026.10.21' : '';
        } catch {
          return '';
        }
      },
      log: (l) => logs.push(l)
    });
    assert.equal(linuxRes.bin, path.join(tempDir, 'yt-dlp_linux'));
    assert.equal(linuxRes.downloaded, true);
    assert.equal(await fs.readFile(macSentinel, 'utf8'), 'MACOS_SENTINEL');
  } finally {
    await new Promise((resolve) => server.close(resolve));
    await fs.rm(tempDir, { recursive: true, force: true });
  }
});

test('CLI reports cached vendored yt-dlp strictly offline without polluting repo vendor dir', async () => {
  const repoWinExistedBefore = await fs.access(REPO_WIN_BIN).then(() => true, () => false);
  const tempDir = await fs.mkdtemp(path.join(os.tmpdir(), 'ensure-runtime-cli-'));
  try {
    const env = {
      ...process.env,
      // Unreachable release base proves CLI never hits the network
      SOCIAL_PARSER_RELEASE_BASE: 'http://127.0.0.1:1'
    };

    if (process.platform !== 'darwin') {
      // Seed an isolated temp vendor binary so CLI runs offline without touching repo scripts/vendor
      const cachedBin = path.join(tempDir, vendorBinaryName(process.platform, process.arch));
      if (process.platform === 'win32') {
        try {
          await fs.link(process.execPath, cachedBin);
        } catch {
          await fs.copyFile(process.execPath, cachedBin);
        }
      } else {
        await fs.writeFile(cachedBin, '#!/bin/sh\necho "2026.10.21"\n');
        await fs.chmod(cachedBin, 0o755);
      }
      env.SOCIAL_PARSER_VENDOR_DIR = tempDir;
    }

    const result = await run(process.execPath, [SCRIPT_PATH], { env });
    assert.equal(result.code, 0, result.stderr);
    assert.match(result.stdout, /^node v/m);
    assert.match(result.stdout, /^yt-dlp \S+ at /m);
    assert.match(result.stdout, /Chrome cookies for YouTube and Instagram/);

    // Verify repo scripts/vendor/yt-dlp.exe was never created by tests
    const repoWinExistsAfter = await fs.access(REPO_WIN_BIN).then(() => true, () => false);
    assert.equal(repoWinExistsAfter, repoWinExistedBefore);
  } finally {
    await fs.rm(tempDir, { recursive: true, force: true });
  }
});
