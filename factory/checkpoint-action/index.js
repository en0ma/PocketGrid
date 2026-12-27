const fs = require('node:fs');
const path = require('node:path');
const {spawn, execFileSync} = require('node:child_process');
const {DefaultArtifactClient} = require('@actions/artifact');

const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
function files(dir) {
  return fs.readdirSync(dir, {withFileTypes: true}).flatMap(entry => {
    const p = path.join(dir, entry.name);
    if (entry.isSymbolicLink()) throw new Error('symlink in checkpoint');
    if (entry.isDirectory()) return files(p);
    if (!entry.isFile()) throw new Error('nonregular file in checkpoint');
    return [p];
  });
}

async function run() {
  const root = process.env.GITHUB_WORKSPACE;
  const evidence = path.join(process.env.RUNNER_TEMP, 'swarm-evidence');
  const checkpointRoot = path.join(evidence, 'checkpoints');
  const uploader = new DefaultArtifactClient();
  const env = {...process.env};
  for (const k of Object.keys(env)) {
    if (/^ACTIONS_(RUNTIME|RESULTS|CACHE|ID_TOKEN)/.test(k)) delete env[k];
  }
  const script = process.env.POCKETGRID_OFFLINE_CHECKPOINT_TEST === 'true'
    ? 'factory/checkpoint-action/offline-fixture.sh' : 'factory/swarm_session.sh';
  const child = spawn('bash', [script], {cwd: root, env, stdio: 'inherit'});
  process.on('SIGTERM', () => child.kill('SIGTERM'));
  process.on('SIGINT', () => child.kill('SIGINT'));
  let exitCode;
  child.on('error', () => {exitCode = 1;});
  child.on('close', code => {exitCode = code ?? 1;});
  const uploaded = new Set();
  let failures = 0;
  const flush = async () => {
    if (!fs.existsSync(checkpointRoot)) return;
    for (const name of fs.readdirSync(checkpointRoot).sort()) {
      if (!/^\d{8}T\d{6}-\d+$/.test(name) || uploaded.has(name)) continue;
      const dir = path.join(checkpointRoot, name);
      if (!fs.lstatSync(dir).isDirectory()) throw new Error('invalid checkpoint directory');
      const list = files(dir);
      execFileSync('sha256sum', ['--check', '--strict', 'SHA256SUMS'], {cwd: dir, stdio: 'ignore'});
      await uploader.uploadArtifact('swarm-checkpoint-'+process.env.GITHUB_RUN_ATTEMPT+'-'+name, list, dir, {retentionDays: 7});
      uploaded.add(name);
      console.log('Durable checkpoint uploaded: '+name);
    }
  };
  // The child retains only read-only GitHub access; artifact token is run-scoped.
  while (exitCode === undefined) {
    try {await flush(); failures = 0;}
    catch (e) {
      console.error('Checkpoint upload failed:', e.message);
      if (++failures >= 3) {child.kill('SIGTERM'); break;}
    }
    await delay(15000);
  }
  while (exitCode === undefined) await delay(1000);
  await flush();
  if (failures >= 3 || exitCode !== 0) process.exitCode = 1;
}
run().catch(e => {console.error(e); process.exitCode = 1;});
