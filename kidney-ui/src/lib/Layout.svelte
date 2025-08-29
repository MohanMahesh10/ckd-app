<script>
  export let route = '';
  let dark = false;
  function toggleDark(){
    dark = !dark;
    document.documentElement.dataset.theme = dark ? 'dark' : '';
  }
  $: document.documentElement.dataset.theme = dark ? 'dark' : '';
</script>

<nav class="nav">
  <div class="brand">Kidney Health</div>
  <button class="hamburger" on:click={() => document.body.classList.toggle('nav-open')} aria-label="Toggle navigation">☰</button>
  <div class="links">
    <a class={route==='/' ? 'active' : ''} href="#/">Home</a>
    <a class={route==='/image' ? 'active' : ''} href="#/image">Image Predict</a>
    <a class={route==='/tabular' ? 'active' : ''} href="#/tabular">Tabular Predict</a>
    <a class={route==='/history' ? 'active' : ''} href="#/history">History</a>
    <button class="toggle" on:click={toggleDark}>{dark ? 'Light' : 'Dark'}</button>
  </div>
</nav>

<main class="container">
  <slot />
  <footer></footer>
  </main>

<style>
  .nav { display:flex; align-items:center; justify-content:space-between; padding: 14px 18px; background: linear-gradient(90deg,#0EA5E9,#10B981); color:white; position:sticky; top:0; z-index:10; box-shadow: 0 2px 10px rgba(0,0,0,0.08); }
  .brand { font-weight: 700; }
  .links a { color: white; margin-left: 14px; text-decoration: none; padding: 6px 10px; border-radius: 8px; }
  .links a.active { background: rgba(255,255,255,0.18); }
  .toggle { margin-left: 14px; background: rgba(255,255,255,0.18); color: white; border: none; border-radius: 8px; padding: 6px 10px; cursor: pointer; }
  .container { max-width: 980px; margin: 0 auto; padding: 18px; }

  .hamburger { display:none; background:transparent; border:none; color:white; font-size:22px; }
  @media (max-width: 768px) {
    .hamburger { display:block; }
    .links { position:fixed; right:12px; top:56px; display:flex; flex-direction:column; gap:8px; background:rgba(15,23,42,0.96); padding:12px; border-radius:10px; transform: scale(0.98); opacity:0; pointer-events:none; transition: opacity .15s ease; }
    body.nav-open .links { opacity:1; pointer-events:auto; }
    .links a, .toggle { margin-left:0; }
  }
  footer { margin-top: 24px; color: #6b7280; }
</style>


