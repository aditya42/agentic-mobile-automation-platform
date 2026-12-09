import { defineConfig } from 'mobilewright';
import { browserStackDriver } from '@browserstack/mobilewright';
const ios = process.env.MOBILE_PLATFORM === 'ios';
if (!process.env.BROWSERSTACK_APP) throw new Error('BROWSERSTACK_APP required');
export default defineConfig({
  testDir: './tests', bundleId: process.env.APP_BUNDLE_ID || 'com.example.mobilequality',
  timeout: 120_000, workers: 1, retries: 0,
  driver: browserStackDriver({ app: process.env.BROWSERSTACK_APP, project: 'Agentic Mobile Quality' }),
  projects: ios ? [{name:'ios',use:{platform:'ios',deviceType:'real',deviceName:new RegExp(process.env.DEVICE_NAME || 'iPhone 15')}}]
    : [{name:'android',use:{platform:'android',deviceType:'real',deviceName:new RegExp(process.env.DEVICE_NAME || 'Google Pixel 8')}}],
  reporter: 'list',
  outputDir: process.env.MOBILE_ARTIFACTS || 'test-results',
});
