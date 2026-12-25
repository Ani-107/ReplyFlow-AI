import {PGlite} from '@electric-sql/pglite'
import {PGLiteSocketServer} from '@electric-sql/pglite-socket'
import {readFileSync,readdirSync} from 'node:fs'
import {vector} from '@electric-sql/pglite-pgvector'
const db=await PGlite.create({extensions:{vector}})
await db.exec(`create schema auth; create role anon; create role authenticated;
create table auth.users(id uuid primary key);
create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid$$;
grant usage on schema auth to authenticated;
`)
const root=new URL('../../../supabase/migrations/',import.meta.url)
for(const file of readdirSync(root).filter(x=>x.endsWith('.sql')).sort()){
 await db.exec(readFileSync(new URL(file,root),'utf8'))
 console.log('Applied',file)
}
console.log((await db.query("select version(),extversion from pg_extension where extname='vector'")).rows)
const server=new PGLiteSocketServer({db,host:'127.0.0.1',port:55487})
await server.start()
console.log('Disposable PostgreSQL listening',process.pid)
