const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
let access = localStorage.getItem('access');
let refresh = localStorage.getItem('refresh');
export function saveTokens(tokens) { access=tokens.access; refresh=tokens.refresh || refresh; localStorage.setItem('access',access); if(tokens.refresh){localStorage.setItem('refresh',refresh)} }
export function clearTokens(){access=null;refresh=null;localStorage.removeItem('access');localStorage.removeItem('refresh')}
async function request(path, options={}, retry=true){
  const headers={...(options.body instanceof FormData?{}:{'Content-Type':'application/json'}),...(options.headers||{})};
  if(access) headers.Authorization=`Bearer ${access}`;
  let response=await fetch(`${API}${path}`,{...options,headers});
  if(response.status===401 && retry && refresh && !path.includes('/auth/')){
    const r=await fetch(`${API}/auth/refresh/`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh})});
    if(r.ok){const data=await r.json();saveTokens(data);return request(path,options,false)}
    clearTokens();window.dispatchEvent(new Event('auth-expired'));
  }
  if(!response.ok){let data={};try{data=await response.json()}catch{};const message=data.detail || Object.values(data).flat().join(' ') || `Ошибка ${response.status}`;throw new Error(message)}
  if(response.status===204)return null;
  const type=response.headers.get('content-type')||'';
  return type.includes('application/json')?response.json():response.blob();
}
export const api={
  get:(p)=>request(p), post:(p,b)=>request(p,{method:'POST',body:JSON.stringify(b)}), patch:(p,b)=>request(p,{method:'PATCH',body:JSON.stringify(b)}), del:(p)=>request(p,{method:'DELETE'}),
  login:(data)=>request('/auth/login/',{method:'POST',body:JSON.stringify(data)},false), register:(data)=>request('/auth/register/',{method:'POST',body:JSON.stringify(data)},false), logout:()=>request('/auth/logout/',{method:'POST',body:JSON.stringify({refresh})},false),
  report:(from,to)=>request(`/admin/report.csv?from=${from}&to=${to}`)
};
