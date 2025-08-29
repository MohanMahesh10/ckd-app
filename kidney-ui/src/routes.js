import Home from './views/Home.svelte';
import ImageView from './views/ImageView.svelte';
import Tabular from './views/Tabular.svelte';
import History from './views/History.svelte';

export const routes = {
  '/': Home,
  '/image': ImageView,
  '/tabular': Tabular,
  '/history': History
};


