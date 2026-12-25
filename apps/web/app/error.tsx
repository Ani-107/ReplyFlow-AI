"use client"
export default function ErrorPage({reset}:{reset:()=>void}){return <section className="card box m-8"><h1>Workspace unavailable</h1><p>Check the current state before repeating a change.</p><button onClick={reset}>Try loading again</button></section>}
