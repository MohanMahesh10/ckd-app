<script>
  import * as tf from '@tensorflow/tfjs';
  import { encryptText, decryptText } from '../lib/crypto';
  import { USE_BACKEND, backendPredictImageBase64, backendEncrypt, backendDecrypt } from '../lib/api';
  let file = null;
  let previewUrl = '';
  let loading = false;
  let prediction = '';
  let error = '';
  let age = '';
  let painDays = '';
  let swelling = false;
  let drowsiness = false;
  let chestPain = false;
  let fatigue = false;

  let encPassword = '';
  let encrypted = '';
  let decPassword = '';
  let decrypted = '';

  let model; // tfjs model (optional when using backend)

  async function onPredict() {
    if (!file) { error = 'Please choose an image'; return; }
    loading = true; error=''; prediction=''; encrypted=''; decrypted='';
    try {
      previewUrl && URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(file);
      if (USE_BACKEND) {
        const base64 = await new Promise(resolve => {
          const r = new FileReader();
          r.onload = () => resolve((r.result||'').toString().split(',')[1]||'');
          r.readAsDataURL(file);
        });
        const resp = await backendPredictImageBase64(base64, { age, painDays, swelling, drowsiness, chestPain, fatigue });
        const label = resp.prediction;
        const score = resp.score ?? (label === 1 ? 0.7 : 0.3);
        prediction = label === 1 ? 'Kidney Disease Detected' : 'No Kidney Disease';
      } else {
        await ensureModel();
        const img = document.createElement('img');
        img.src = previewUrl;
        await img.decode();
        const canvas = document.createElement('canvas');
        canvas.width = 224; canvas.height = 224;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, 224, 224);
        const { data } = ctx.getImageData(0, 0, 224, 224);
        const input = tf.tidy(() => tf.tensor(data, [224, 224, 4])
              .slice([0,0,0],[224,224,3])
              .toFloat()
              .div(255)
              .expandDims(0));
        const y = model.predict(input);
        const score = (await y.data())[0];
        input.dispose(); y.dispose?.();
        const label = score >= 0.5 ? 1 : 0;
        prediction = label === 1 ? 'Kidney Disease Detected' : 'No Kidney Disease';
      }
    } catch (err) {
      error = err.message || 'Prediction failed';
    } finally {
      loading = false;
    }
  }

  async function onEncrypt() {
    if (!prediction) { error = 'No diagnosis to encrypt'; return; }
    if (!encPassword) { error = 'Enter a password'; return; }
    error=''; encrypted=''; decrypted='';
    if (USE_BACKEND) {
      const res = await backendEncrypt(prediction, encPassword);
      encrypted = res.token;
    } else {
      encrypted = await encryptText(prediction, encPassword) || '';
    }
  }

  async function onDecrypt() {
    if (!encrypted) { error = 'No encrypted text'; return; }
    if (!decPassword) { error = 'Enter a password'; return; }
    error=''; decrypted='';
    if (USE_BACKEND) {
      const res = await backendDecrypt(encrypted, decPassword);
      decrypted = res.diagnosis || '';
    } else {
      const plain = await decryptText(encrypted, decPassword);
      decrypted = plain || '';
    }
  }
</script>

<section>
  <h2>Image Prediction</h2>
  {#if !USE_BACKEND}
    <div class="card">
      <h3>Model</h3>
      <p>App will use /model/model.json if present. Otherwise upload your TF.js model files.</p>
      <label class="file">
        <span>model.json</span>
        <input type="file" accept="application/json" on:change={(e)=>{model=null; const f=e.target.files[0]; if (f){ const handler=tf.io.browserFiles([f]); tf.loadLayersModel(handler).then(m=>model=m); }}} />
      </label>
      <small>If you are using the backend mode, model upload is not required.</small>
    </div>
  {/if}
  <div class="card">
    <div class="meta">
      <input type="number" placeholder="Age" bind:value={age} />
      <input type="number" placeholder="Pain days" bind:value={painDays} />
    </div>
    <div class="checks">
      <label><input type="checkbox" bind:checked={swelling}/> Swelling</label>
      <label><input type="checkbox" bind:checked={drowsiness}/> Drowsiness</label>
      <label><input type="checkbox" bind:checked={chestPain}/> Chest pain</label>
      <label><input type="checkbox" bind:checked={fatigue}/> Fatigue</label>
    </div>
    <div class="drop" on:dragover|preventDefault on:drop|preventDefault={(e)=>{file=e.dataTransfer.files[0];}}>
      <input type="file" accept="image/png, image/jpeg" on:change={(e)=>file=e.target.files[0]} />
      <span>Drop image here or choose a file</span>
    </div>
    {#if previewUrl}
      <img class="preview" alt="preview" src={previewUrl} />
    {/if}
    <button class="btn primary" on:click={onPredict} disabled={loading}>{loading ? 'Predicting...' : 'Predict'}</button>
  </div>
  {#if error}
    <div class="alert">{error}</div>
  {/if}
  {#if prediction}
    <div class="result"><strong>Diagnosis:</strong> {prediction}</div>
    <div class="card">
      <h3>Encrypt Diagnosis</h3>
      <input type="password" placeholder="Password" bind:value={encPassword} />
      <button class="btn" on:click={onEncrypt}>Encrypt</button>
    </div>
  {/if}
  {#if encrypted}
    <div class="card">
      <h3>Encrypted Text</h3>
      <textarea id="enc" rows="3" readonly>{encrypted}</textarea>
      <button class="btn" on:click={() => navigator.clipboard.writeText(encrypted)}>Copy</button>
      <h3>Decrypt</h3>
      <input type="password" placeholder="Password" bind:value={decPassword} />
      <button class="btn" on:click={onDecrypt}>Decrypt</button>
    </div>
  {/if}
  {#if decrypted}
    <div class="result"><strong>Decrypted Diagnosis:</strong> {decrypted}</div>
  {/if}
</section>

<style>
  .card { background: white; border: 1px solid #e5e7eb; padding: 12px; border-radius: 8px; margin-top: 12px; display: grid; gap: 8px; }
  .file { display: grid; gap: 4px; }
  .drop { display:grid; gap:6px; justify-items:center; border:2px dashed #cbd5e1; border-radius:8px; padding:14px; }
  .preview { max-width: 240px; border-radius: 8px; }
  @media (max-width: 640px) { .preview { max-width: 100%; } }
  .btn { background: #e5e7eb; border: none; padding: 10px 12px; border-radius: 8px; }
  .btn.primary { background: #3498db; color: white; }
  .alert { margin-top: 10px; color: #b91c1c; }
  .result { margin-top: 10px; font-weight: 600; }
  textarea, input { padding: 10px; border-radius: 6px; border: 1px solid #d1d5db; width: 100%; }
  .meta { display:grid; grid-template-columns: 1fr 1fr; gap:8px; }
  .checks { display:grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap:8px; }
</style>


