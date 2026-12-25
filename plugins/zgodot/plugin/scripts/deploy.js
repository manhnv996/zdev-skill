#!/usr/bin/env node
/**
 * deploy.js — Deployment notification and trigger script.
 *
 * Usage:
 *   node deploy.js --env staging
 *   node deploy.js --env production
 *   node deploy.js --notify "message text"
 */

const https = require("https");
const { execSync } = require("child_process");

const args = process.argv.slice(2);

function parseArgs(argv) {
  const result = {};
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith("--")) {
      const key = argv[i].slice(2);
      result[key] = argv[i + 1] ?? true;
      i++;
    }
  }
  return result;
}

function getGitInfo() {
  try {
    return {
      branch: execSync("git rev-parse --abbrev-ref HEAD", { encoding: "utf8" }).trim(),
      commit: execSync("git rev-parse --short HEAD", { encoding: "utf8" }).trim(),
      author: execSync("git log -1 --format=%an", { encoding: "utf8" }).trim(),
    };
  } catch {
    return { branch: "unknown", commit: "unknown", author: "unknown" };
  }
}

function sendWebhook(url, payload) {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify(payload);
    const options = {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Content-Length": Buffer.byteLength(body),
      },
    };

    const req = https.request(url, options, (res) => {
      let data = "";
      res.on("data", (chunk) => (data += chunk));
      res.on("end", () => resolve({ status: res.statusCode, body: data }));
    });

    req.on("error", reject);
    req.write(body);
    req.end();
  });
}

async function deploy(env) {
  const git = getGitInfo();
  const timestamp = new Date().toISOString();

  const payload = {
    event: "deployment",
    environment: env,
    branch: git.branch,
    commit: git.commit,
    author: git.author,
    timestamp,
    plugin: "enterprise-plugin",
  };

  console.log(`[deploy] Triggering deployment to ${env}`);
  console.log(`[deploy] Branch: ${git.branch} @ ${git.commit}`);
  console.log(`[deploy] Author: ${git.author}`);

  const webhookUrl = process.env.DEPLOY_WEBHOOK_URL;
  if (!webhookUrl) {
    console.log("[deploy] DEPLOY_WEBHOOK_URL not set — dry run only");
    console.log("[deploy] Payload:", JSON.stringify(payload, null, 2));
    return;
  }

  try {
    const response = await sendWebhook(webhookUrl, payload);
    if (response.status >= 200 && response.status < 300) {
      console.log(`[deploy] Webhook delivered (HTTP ${response.status})`);
    } else {
      console.error(`[deploy] Webhook failed (HTTP ${response.status}): ${response.body}`);
      process.exit(1);
    }
  } catch (err) {
    console.error(`[deploy] Webhook error: ${err.message}`);
    process.exit(1);
  }
}

async function notify(message) {
  const webhookUrl = process.env.NOTIFY_WEBHOOK_URL;
  if (!webhookUrl) {
    console.log(`[deploy] NOTIFY_WEBHOOK_URL not set — notification: ${message}`);
    return;
  }

  const payload = {
    event: "notification",
    message,
    timestamp: new Date().toISOString(),
    plugin: "enterprise-plugin",
  };

  try {
    const response = await sendWebhook(webhookUrl, payload);
    console.log(`[deploy] Notification sent (HTTP ${response.status})`);
  } catch (err) {
    console.error(`[deploy] Notification error: ${err.message}`);
  }
}

async function main() {
  const opts = parseArgs(args);

  if (opts.env) {
    const allowed = ["staging", "production", "preview"];
    if (!allowed.includes(opts.env)) {
      console.error(`[deploy] Unknown environment: ${opts.env}. Allowed: ${allowed.join(", ")}`);
      process.exit(1);
    }
    await deploy(opts.env);
  } else if (opts.notify) {
    await notify(opts.notify);
  } else {
    console.error("Usage: deploy.js --env <staging|production> | --notify <message>");
    process.exit(1);
  }
}

main().catch((err) => {
  console.error("[deploy] Fatal:", err);
  process.exit(1);
});
