#!/usr/bin/env node
/**
 * Weekly newsletter notification sender.
 *
 * Reads subscriber list from config/newsletter-subscribers.json and sends
 * an email notification via SMTP (nodemailer) to each registered address.
 *
 * Required environment variables:
 *   SMTP_HOST     - SMTP server hostname (e.g. smtp.gmail.com)
 *   SMTP_PORT     - SMTP port (default: 587)
 *   SMTP_USER     - SMTP auth username
 *   SMTP_PASS     - SMTP auth password / app password
 *   NEWSLETTER_URL - (optional) override for the weekly news page URL
 */

import { createTransport } from "nodemailer";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

interface Subscriber {
	email: string;
	name: string;
	addedAt: string;
}

interface NewsletterConfig {
	subscribers: Subscriber[];
	newsletter: {
		websiteUrl: string;
		fromName: string;
		subject: string;
	};
}

function loadConfig(): NewsletterConfig {
	const configPath = resolve(
		import.meta.dirname ?? __dirname,
		"../config/newsletter-subscribers.json",
	);
	const raw = readFileSync(configPath, "utf-8");
	return JSON.parse(raw) as NewsletterConfig;
}

function buildHtmlBody(websiteUrl: string): string {
	return `
<!DOCTYPE html>
<html lang="ja">
<head><meta charset="utf-8"></head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 600px; margin: 0 auto; padding: 24px; color: #333;">
  <div style="text-align: center; padding: 24px 0; border-bottom: 2px solid #e5e7eb;">
    <h1 style="margin: 0; font-size: 24px; color: #111;">NSCo AI Weekly</h1>
  </div>
  <div style="padding: 32px 0;">
    <p style="font-size: 16px; line-height: 1.6;">
      今週の週次ニュースが発行されました。
    </p>
    <p style="font-size: 16px; line-height: 1.6;">
      最新の更新内容は、以下のリンクからご覧いただけます。
    </p>
    <div style="text-align: center; padding: 24px 0;">
      <a href="${websiteUrl}"
         style="display: inline-block; padding: 12px 32px; background-color: #2563eb; color: #fff; text-decoration: none; border-radius: 6px; font-size: 16px; font-weight: 600;">
        週次ニュースを読む
      </a>
    </div>
  </div>
  <div style="border-top: 1px solid #e5e7eb; padding-top: 16px; text-align: center; font-size: 12px; color: #9ca3af;">
    <p>このメールは NSCo AI Weekly の自動配信です。</p>
    <p>配信停止をご希望の場合は管理者にお問い合わせください。</p>
  </div>
</body>
</html>`.trim();
}

function buildTextBody(websiteUrl: string): string {
	return [
		"NSCo AI Weekly",
		"",
		"今週の週次ニュースが発行されました。",
		"",
		"最新の更新内容は、以下のリンクからご覧いただけます。",
		websiteUrl,
		"",
		"---",
		"このメールは NSCo AI Weekly の自動配信です。",
		"配信停止をご希望の場合は管理者にお問い合わせください。",
	].join("\n");
}

async function main(): Promise<void> {
	const { SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, NEWSLETTER_URL } =
		process.env;

	if (!SMTP_HOST || !SMTP_USER || !SMTP_PASS) {
		console.error(
			"Missing required env vars: SMTP_HOST, SMTP_USER, SMTP_PASS",
		);
		process.exit(1);
	}

	const config = loadConfig();
	const websiteUrl =
		NEWSLETTER_URL && NEWSLETTER_URL.length > 0
			? NEWSLETTER_URL
			: config.newsletter.websiteUrl;

	const transporter = createTransport({
		host: SMTP_HOST,
		port: Number(SMTP_PORT ?? "587"),
		secure: Number(SMTP_PORT ?? "587") === 465,
		auth: { user: SMTP_USER, pass: SMTP_PASS },
	});

	const htmlBody = buildHtmlBody(websiteUrl);
	const textBody = buildTextBody(websiteUrl);

	let successCount = 0;
	let failCount = 0;

	for (const subscriber of config.subscribers) {
		try {
			await transporter.sendMail({
				from: `"${config.newsletter.fromName}" <${SMTP_USER}>`,
				to: subscriber.email,
				subject: config.newsletter.subject,
				text: textBody,
				html: htmlBody,
			});
			console.log(`✓ Sent to ${subscriber.email}`);
			successCount++;
		} catch (err) {
			console.error(`✗ Failed to send to ${subscriber.email}:`, err);
			failCount++;
		}
	}

	console.log(
		`\nDone: ${successCount} sent, ${failCount} failed, ${config.subscribers.length} total`,
	);

	if (failCount > 0) {
		process.exit(1);
	}
}

main();
