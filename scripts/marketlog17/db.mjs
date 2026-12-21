import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const { default: EmbeddedPostgres } = await import(pathToFileURL(resolve('node_modules/embedded-postgres/dist/index.js')));
const directory = resolve('postgres');
const cluster = new EmbeddedPostgres({
    databaseDir: directory, user: 'personalab', password: process.env.PG_DEMO_PASSWORD,
    port: 55443, persistent: true, autoRehydrateSymlinks: true, createPostgresUser: false,
    postgresFlags: ['-h','127.0.0.1'], onLog: () => {}, onError: console.error
});
if (!existsSync(resolve(directory, 'PG_VERSION'))) await cluster.initialise();
await cluster.start();
try {
    const client = cluster.getPgClient();
    await client.connect();
    const found = await client.query("SELECT 1 FROM pg_database WHERE datname = 'personalab'");
    if (!found.rowCount) await cluster.createDatabase('personalab');
    await client.end();
    console.log('READY');
    for await (const chunk of process.stdin) break;
} finally {
    await cluster.stop();
}
