<script>
  import { USE_BACKEND, backendListRecords, backendDecrypt } from '../lib/api';
  import { onMount } from 'svelte';
  let records = [];
  let error = '';
  let password = '';
  let decrypted = '';

  async function load() {
    error=''; records=[];
    if (!USE_BACKEND) { error = 'History requires backend mode enabled.'; return; }
    try {
      records = await backendListRecords();
    } catch (e) {
      error = e.message || 'Failed to load records';
    }
  }

  async function onDecrypt(token) {
    decrypted = '';
    if (!password) { error='Enter password'; return; }
    try {
      const res = await backendDecrypt(token, password);
      decrypted = res.diagnosis || '';
    } catch (e) {
      error = e.message || 'Failed to decrypt';
    }
  }

  onMount(load);
</script>

<section>
  <h2>Patient History</h2>
  {#if error}
    <div class="alert">{error}</div>
  {/if}
  <div class="controls">
    <input type="password" placeholder="Enter password to decrypt" bind:value={password} />
    <button class="btn" on:click={load}>Reload</button>
  </div>
  <div class="list">
    {#each records as r}
      <div class="card">
        <div class="row"><strong>Created:</strong> {r.createdAt}</div>
        <div class="row"><strong>Age:</strong> {r.age || '-'} &nbsp; <strong>Pain days:</strong> {r.painDays || '-'}</div>
        <textarea rows="2" readonly>{r.token}</textarea>
        <div class="actions">
          <button class="btn" on:click={() => navigator.clipboard.writeText(r.token)}>Copy token</button>
          <button class="btn primary" on:click={() => onDecrypt(r.token)}>Decrypt</button>
        </div>
      </div>
    {/each}
  </div>
  {#if decrypted}
    <div class="result"><strong>Decrypted Diagnosis:</strong> {decrypted}</div>
  {/if}
</section>

<style>
  .controls { display:flex; gap:10px; margin-bottom:12px; }
  .list { display:grid; gap:12px; }
  .card { background:white; border:1px solid #e5e7eb; padding:12px; border-radius:8px; }
  .row { margin-bottom:6px; }
  .actions { display:flex; gap:8px; }
  .btn { background:#e5e7eb; border:none; padding:10px 12px; border-radius:8px; }
  .btn.primary { background:#3498db; color:white; }
  .alert { color:#b91c1c; margin-bottom:10px; }
  textarea { width:100%; padding:10px; border:1px solid #d1d5db; border-radius:6px; }
</style>


