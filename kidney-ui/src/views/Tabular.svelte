<script>
  import * as tf from '@tensorflow/tfjs';
  import { USE_BACKEND, backendPredictTabular } from '../lib/api';
  let fields = ['age','bp','sg','al','su','rbc','pc','pcc','ba','bgr','bu','sc','sod','pot','hemo','pcv','wc','rc','htn','dm','cad','appet','pe','ane'];
  let values = Object.fromEntries(fields.map(f => [f, '']));
  let loading = false;
  let result = '';
  let scorePct = '';
  let error = '';
  let model;
  let modelJson = null;
  let modelBins = [];

  async function ensureModel() {
    if (model) return;
    try {
      model = await tf.loadLayersModel('/tabular/model.json');
    } catch (e) {
      if (!modelJson) throw new Error('Missing tabular model. Upload model.json below.');
      const files = [modelJson, ...modelBins];
      const handler = tf.io.browserFiles(files);
      model = await tf.loadLayersModel(handler);
    }
  }

  function toTensor() {
    const arr = fields.map(f => Number(values[f] || 0));
    return tf.tensor(arr, [1, arr.length]);
  }

  async function onPredict() {
    loading = true; error=''; result='';
    try {
      const arr = fields.map(f => Number(values[f] || 0));
      if (USE_BACKEND) {
        const resp = await backendPredictTabular(arr);
        const label = resp.prediction;
        const score = resp.score ?? (label === 1 ? 0.7 : 0.3);
        result = label === 1 ? 'Kidney Disease Detected' : 'No Kidney Disease';
        scorePct = `Probability: ${(score * 100).toFixed(1)}%`;
      } else {
        await ensureModel();
        const x = tf.tensor(arr, [1, arr.length]);
        const y = model.predict(x);
        const score = (await y.data())[0];
        x.dispose(); y.dispose?.();
        const label = score >= 0.5 ? 1 : 0;
        result = label === 1 ? 'Kidney Disease Detected' : 'No Kidney Disease';
        scorePct = `Probability: ${(score * 100).toFixed(1)}%`;
      }
    } catch (e) {
      error = e.message || 'Prediction failed';
    } finally {
      loading = false;
    }
  }
</script>

<section>
  <h2>Tabular Prediction</h2>
  <div class="card">
    <h3>Model</h3>
    <p>Uses /tabular/model.json if present. Otherwise upload TF.js tabular model files below.</p>
    <label class="file">
      <span>model.json</span>
      <input type="file" accept="application/json" on:change={(e)=>{model=null; modelJson = e.target.files[0]||null;}} />
    </label>
    <label class="file">
      <span>weight shards (.bin)</span>
      <input multiple type="file" accept="application/octet-stream,.bin" on:change={(e)=>{model=null; modelBins = Array.from(e.target.files||[]);}} />
    </label>
  </div>
  <div class="grid">
    {#each fields as f}
      <label>
        <span>{f}</span>
        <input type="number" bind:value={values[f]} />
      </label>
    {/each}
  </div>
  <div class="actions">
    <button class="btn" on:click={()=>{values={age:'58',bp:'80',sg:'1.025',al:'0',su:'0',rbc:'0',pc:'0',pcc:'0',ba:'0',bgr:'131',bu:'18',sc:'1.1',sod:'141',pot:'3.5',hemo:'15.8',pcv:'53',wc:'6800',rc:'6.1',htn:'1',dm:'0',cad:'0',appet:'0',pe:'1',ane:'0'};}}>Fill Sample</button>
    <button class="btn primary" on:click={onPredict} disabled={loading}>{loading ? 'Predicting...' : 'Predict'}</button>
  </div>
  {#if error}
    <div class="alert">{error}</div>
  {/if}
  {#if result}
    <div class="result">{result} {#if scorePct}<span class="muted">({scorePct})</span>{/if}</div>
  {/if}
</section>

<style>
  .grid { display: grid; grid-template-columns: repeat(auto-fill,minmax(180px,1fr)); gap: 10px; margin-bottom: 12px; }
  label { display: grid; gap: 4px; }
  input { padding: 8px; border: 1px solid #d1d5db; border-radius: 6px; }
  .card { background: white; border: 1px solid #e5e7eb; padding: 12px; border-radius: 8px; margin-top: 12px; display: grid; gap: 8px; }
  .file { display: grid; gap: 4px; }
  .btn.primary { background: #3498db; color: white; border: none; padding: 10px 12px; border-radius: 8px; }
  .btn { background: #e5e7eb; border: none; padding: 10px 12px; border-radius: 8px; }
  .actions { display:flex; gap:10px; }
  .alert { margin-top: 10px; color: #b91c1c; }
  .result { margin-top: 10px; font-weight: 600; }
  .muted { color:#6b7280; font-weight:400; }
  @media (max-width: 640px) {
    .grid { grid-template-columns: 1fr 1fr; }
    .actions { flex-direction: column; }
  }
</style>


