<script>
  import './app.css';
  import Layout from './lib/Layout.svelte';
  import { routes } from './routes';
  import { onMount } from 'svelte';

  let route = '/';
  let View = routes[route];

  function syncRoute() {
    const hash = window.location.hash || '#/';
    const path = hash.slice(1);
    route = path;
    View = routes[route] || routes['/'];
  }

  onMount(() => {
    syncRoute();
    window.addEventListener('hashchange', syncRoute);
    return () => window.removeEventListener('hashchange', syncRoute);
  });
</script>

<Layout {route}>
  <svelte:component this={View} />
</Layout>

<style>
  :global(html, body) {
    margin: 0;
    padding: 0;
    font-family: system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif;
    background: #f7f7f7;
  }
</style>
