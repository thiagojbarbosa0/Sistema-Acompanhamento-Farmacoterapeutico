'use strict';
const GROUPS = [
  ['Visão geral', [['overview','▦','Painel geral']]],
  ['Pessoas e estabelecimentos', [['paciente','♙','Pacientes'],['contato_emergencia','☎','Contatos de emergência'],['profissional_saude','♧','Profissionais'],['medico','◦','Médicos'],['farmaceutico','◦','Farmacêuticos'],['enfermeiro','◦','Enfermeiros'],['estagiario','♙','Estagiários'],['estabelecimento_saude','⌂','Estabelecimentos']]],
  ['Atendimentos e medições', [['consulta','▤','Consultas'],['atendimento','◫','Atendimentos'],['agendamento_medicao','▦','Agendamentos'],['agendamento_parametro','↔','Parâmetros agendados'],['tipo_parametro','⌁','Tipos de parâmetro'],['medicao_clinica','▥','Medições clínicas']]],
  ['Farmacoterapia e histórico', [['medicamento','✚','Medicamentos'],['uso_medicamento','◷','Uso de medicamentos'],['reacao_alergica','!','Reações alérgicas'],['condicao_saude','♡','Condições de saúde'],['paciente_condicao','↔','Condições do paciente'],['resultado_exame','▣','Resultados de exames']]]
];
const TITLES = Object.fromEntries(GROUPS.flatMap(([,xs])=>xs.map(([id,,name])=>[id,name])));
const state = {meta:{},resource:'overview',data:[],total:0,offset:0,limit:30,edit:null,filter:'',cache:{}};
const el = id => document.getElementById(id);
const escapeHtml = v => String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nice = s => s.replaceAll('_',' ').replace(/\b\w/g,x=>x.toUpperCase()).replace(/\bId\b/g,'ID').replace(/\bCpf\b/g,'CPF').replace(/\bCns\b/g,'CNS');
async function api(path, options={}) {const res=await fetch(path,{headers:{'Content-Type':'application/json'},...options});if(res.status===204)return null;let j=await res.json().catch(()=>({detail:'Resposta inválida do servidor'}));if(!res.ok)throw new Error(typeof j.detail==='string'?j.detail:JSON.stringify(j.detail));return j;}
function message(t='',success=false){el('message').textContent=t;el('message').classList.toggle('success',success);}
function navigate(resource){state.resource=resource;state.offset=0;state.filter='';el('search').value='';el('navigation').querySelectorAll('[data-table]').forEach(n=>n.classList.toggle('active',n.dataset.table===resource));el('pageTitle').textContent=TITLES[resource]||nice(resource);el('breadcrumb').textContent=TITLES[resource]||resource;el('pageDescription').textContent=resource==='overview'?'Panorama dos dados e registros do acompanhamento.':'Cadastre, consulte, edite e exclua registros desta relação.';el('overview').classList.toggle('hidden',resource!=='overview');el('listing').classList.toggle('hidden',resource==='overview');el('primaryAction').classList.toggle('hidden',resource==='overview');el('sidebar')?.classList.remove('open');message();if(resource==='overview'){resetPatient();loadOverview();}else loadList();}
function renderNav(){el('navigation').innerHTML=GROUPS.map(([group,items])=>`<div class="nav-group">${group}</div>${items.map(([id,icon,name])=>`<button class="nav-item" data-table="${id}"><span class="nav-icon">${icon}</span>${name}</button>`).join('')}`).join('');el('navigation').addEventListener('click',e=>{const b=e.target.closest('[data-table]');if(b)navigate(b.dataset.table)});}
async function loadOverview(){try{const s=await api('/api/stats');const keys=[['paciente','Pacientes cadastrados','Registros de pacientes'],['consulta','Consultas','Consultas registradas'],['medicao_clinica','Medições clínicas','Aferições realizadas'],['uso_medicamento','Tratamentos','Usos de medicamentos']];el('statCards').innerHTML=keys.map(([key,label,note])=>`<div class="stat"><div class="stat-title">${label}</div><strong>${s.counts[key]||0}</strong><div class="stat-note">${note}</div></div>`).join('');el('quickModules').innerHTML=['paciente','consulta','agendamento_medicao','medicao_clinica','uso_medicamento','resultado_exame'].map(k=>`<button class="quick-module" data-shortcut="${k}">${TITLES[k]}<span>↗</span></button>`).join('');el('quickModules').querySelectorAll('[data-shortcut]').forEach(b=>b.addEventListener('click',()=>navigate(b.dataset.shortcut)));loadReports();const p=await api('/api/paciente?limit=500');const options=p.items.map(x=>`<option value="${x.cpf}">${escapeHtml(x.nome_completo)} · #${x.cpf}</option>`);el('patientSelect').innerHTML='<option value="">Selecione um paciente</option>'+options.join('');}catch(err){message('Não foi possível carregar o panorama: '+err.message);}}
async function loadReports(){const configs=[['agendamentos-pendentes','reportAppointments',r=>[r.paciente,`${r.data_prevista} às ${r.horario_previsto} · ${r.profissional}`]],['tratamentos-ativos','reportTreatments',r=>[r.paciente,`${r.nome_medicamento} · ${r.dose_prescrita}`]],['medicoes-fora-faixa','reportMeasurements',r=>[r.paciente,`${r.parametro}: ${r.valor} ${r.unidade_medida}`]]];await Promise.all(configs.map(async([url,id,formatter])=>{try{const result=await api('/api/relatorios/'+url+'?limit=4');el(id).innerHTML=result.items.length?result.items.map(x=>{const [name,detail]=formatter(x);return `<div class="report-item"><b>${escapeHtml(name)}</b><span>${escapeHtml(detail)}</span></div>`}).join(''):'<div class="report-empty">Nenhum registro correspondente.</div>';}catch(err){el(id).textContent='Relatório indisponível: '+err.message;}}));}
const consultationHistory = { limit: 10, offset: 0, total: 0, request: null };

function resetPatient() {
  consultationHistory.request?.abort();
  consultationHistory.request = null;
  el('patientSummary').textContent = 'Selecione um paciente para visualizar seu histórico.';
  el('consultationHistory').classList.add('hidden');
  el('historyResults').classList.add('hidden');
  el('historyRows').replaceChildren();
}

async function loadPatient() {
  const cpf = el('patientSelect').value;
  resetPatient();
  if (!cpf) return;

  const request = new AbortController();
  consultationHistory.request = request;
  consultationHistory.offset = 0;
  consultationHistory.total = 0;
  el('patientSummary').textContent = 'Carregando prontuário…';
  try {
    const data = await api(`/api/prontuario/${encodeURIComponent(cpf)}?incluir_consultas=false`, { signal: request.signal });
    if (request.signal.aborted) return;
    const p = data.paciente;
    const sections = [
      ['atendimento', 'Atendimentos'], ['medicao_clinica', 'Medições clínicas'],
      ['agendamento_medicao', 'Agendamentos'], ['uso_medicamento', 'Uso de medicamentos'],
      ['reacao_alergica', 'Reações alérgicas'], ['paciente_condicao', 'Condições de saúde'],
      ['resultado_exame', 'Exames']
    ];
    el('patientSummary').innerHTML = `<strong>${escapeHtml(p.nome_completo)}</strong>
      <div class="muted">CPF: ${escapeHtml(p.cpf)} · Nascimento: ${escapeHtml(p.data_nascimento)} · Idade: ${escapeHtml(data.idade)} anos</div>
      ${sections.map(([key, label]) => `<div class="entry"><b>${label}:</b> ${data[key].length} registro(s)</div>`).join('')}`;
    el('consultationHistory').classList.remove('hidden');
    await loadConsultationPage(0);
  } catch (error) {
    if (!request.signal.aborted) el('patientSummary').textContent = 'Erro ao carregar o prontuário: ' + error.message;
  }
}

async function loadConsultationPage(offset) {
  const cpf = el('patientSelect').value;
  const request = consultationHistory.request;
  if (!request) return;

  const { limit } = consultationHistory;
  const status = el('historyStatus');
  const previous = el('historyPrevious');
  const next = el('historyNext');
  previous.disabled = next.disabled = true;
  status.textContent = 'Carregando consultas…';
  try {
    const data = await api(`/api/prontuario/${encodeURIComponent(cpf)}/consultas?limit=${limit}&offset=${offset}`,
      { signal: request.signal });
    if (request.signal.aborted) return;
    if (offset > 0 && data.items.length === 0) {
      await loadConsultationPage(0);
      return;
    }
    consultationHistory.offset = data.offset;
    consultationHistory.total = data.total;
    const dateFormat = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2}).*$/;
    el('historyRows').innerHTML = data.items.map(item => {
      const date = item.data_realizacao.replace(dateFormat, '$3/$2/$1 às $4');
      return `<tr><td>${escapeHtml(date)}</td><td>${escapeHtml(item.profissional)}</td>
        <td>${escapeHtml(item.estabelecimento)}</td><td>${escapeHtml(item.especialidade_medica ?? '—')}</td></tr>`;
    }).join('');
    el('historyResults').classList.toggle('hidden', data.total === 0);
    status.textContent = data.total
      ? `Consultas ${data.offset + 1}–${data.offset + data.items.length} de ${data.total}.`
      : 'Nenhuma consulta registrada para este paciente.';
  } catch (error) {
    if (!request.signal.aborted) status.textContent = 'Erro ao carregar as consultas. ' + error.message;
  } finally {
    if (!request.signal.aborted) {
      previous.disabled = consultationHistory.offset === 0;
      next.disabled = consultationHistory.offset + limit >= consultationHistory.total;
    }
  }
}

function columnsFor(t){const all=state.meta[t].fields;return all.slice(0,Math.min(all.length,7));}
function recordKey(row){return state.meta[state.resource].primary_key.map(k=>row[k]).join(',');}
function viewCell(v){if(v==null)return '<span class="muted">—</span>';if(typeof v==='boolean')return v?'Sim':'Não';return escapeHtml(String(v).length>110?String(v).slice(0,108)+'…':v);}
async function loadList(){try{const r=state.resource;const data=await api(`/api/${r}?limit=${state.limit}&offset=${state.offset}`);if(state.resource!==r)return;state.data=data.items;state.total=data.total;drawTable();}catch(err){message('Falha ao obter registros: '+err.message);}}
function drawTable(){const rowsFiltered=state.data.filter(row=>Object.values(row).some(v=>String(v??'').toLowerCase().includes(state.filter.toLowerCase())));const columns=columnsFor(state.resource);el('tableHead').innerHTML=`<tr>${columns.map(x=>`<th>${nice(x.name)}</th>`).join('')}<th class="actions-cell">Ações</th></tr>`;el('tableBody').innerHTML=rowsFiltered.map(row=>`<tr>${columns.map(x=>`<td title="${escapeHtml(row[x.name]??'')}">${viewCell(row[x.name])}</td>`).join('')}<td class="actions-cell"><button class="table-btn" data-edit="${escapeHtml(recordKey(row))}">Editar</button><button class="table-btn danger" data-del="${escapeHtml(recordKey(row))}">Excluir</button></td></tr>`).join('');el('empty').classList.toggle('hidden',rowsFiltered.length!==0);el('listCount').textContent=`${state.total?state.offset+1:0}–${Math.min(state.offset+state.data.length,state.total)} de ${state.total}`;el('prevPage').disabled=state.offset===0;el('nextPage').disabled=state.offset+state.limit>=state.total;}
function inputType(f){if(f.type.startsWith('DATE') && !f.type.startsWith('DATETIME'))return 'date';if(f.type.startsWith('DATETIME'))return 'datetime-local';if(f.type.startsWith('INTEGER'))return 'number';if(f.type.startsWith('NUMERIC'))return 'number';return 'text';}
function valueForInput(f,value){if(value==null)return '';if(f.type.startsWith('DATETIME'))return String(value).slice(0,16);return value;}
async function optionValues(ref){if(state.cache[ref])return state.cache[ref];const x=await api(`/api/${ref}?limit=500`);const options=x.items.map(r=>{const pk=state.meta[ref].primary_key;const id=r[pk[0]];const name=r.nome_completo||r.nome_medicamento||r.nome_tipo||r.nome_estabelecimento||r.nome_condicao||r.nome_exame||r.nome||'';return{id,label:String(id)+(name?' · '+name:'')}});state.cache[ref]=options;return options;}
async function fieldHTML(f,row){const value=row?.[f.name];const req=f.required||(f.primary_key&&!f.auto);const required=req?'required':'';const suffix=req?'<span class="required-star"> *</span>':'';const label=`<label for="f_${f.name}">${nice(f.name)}${suffix}</label>`;let control='';if(f.type==='BOOLEAN')control=`<select name="${f.name}" id="f_${f.name}"><option value="true" ${value===true?'selected':''}>Sim</option><option value="false" ${value===false||value==null?'selected':''}>Não</option></select>`;
else if(f.foreign_keys.length===1){const ref=f.foreign_keys[0].table;let opts=[];try{opts=await optionValues(ref);}catch(_){/* use fallback numeric input */}control=opts.length?`<select name="${f.name}" id="f_${f.name}" ${required}><option value="">— Selecione —</option>${opts.map(o=>`<option value="${escapeHtml(o.id)}" ${String(value)===String(o.id)?'selected':''}>${escapeHtml(o.label)}</option>`).join('')}</select>`:`<input type="${inputType(f)}" name="${f.name}" id="f_${f.name}" value="${escapeHtml(valueForInput(f,value))}" ${required}>`;
}else if(f.type==='TEXT')control=`<textarea id="f_${f.name}" name="${f.name}" ${required}>${escapeHtml(value??'')}</textarea>`;
else{const type=inputType(f);control=`<input type="${type}" name="${f.name}" id="f_${f.name}" value="${escapeHtml(valueForInput(f,value))}" ${type==='number'&&f.type.startsWith('NUMERIC')?'step="any"':''} ${required}>`;}
return `<div class="field">${label}${control}<small>${f.foreign_keys.length?'Vinculado a '+f.foreign_keys.map(x=>x.table).join(', '):f.type}</small></div>`;
}
async function openEditor(row=null){el('formError').textContent='';state.edit=row;const meta=state.meta[state.resource];el('editorTitle').textContent=(row?'Editar':'Novo registro')+' · '+TITLES[state.resource];el('formFields').innerHTML='<p class="muted">Carregando campos…</p>';el('editor').showModal();const onlyPK=meta.fields.every(f=>f.primary_key);const all=meta.fields.filter(f=>row ? (!f.primary_key||onlyPK) : !f.auto);const html=await Promise.all(all.map(f=>fieldHTML(f,row)));el('formFields').innerHTML=html.join('');}
async function saveEditor(e){e.preventDefault();el('formError').textContent='';const saveBtn=el('editorForm').querySelector('[type=submit]');saveBtn.disabled=true;const form=new FormData(el('editorForm'));const body={};for(const f of state.meta[state.resource].fields){if(!form.has(f.name))continue;let value=form.get(f.name);if(value===''){if(f.type==='BOOLEAN')value=false;else value=null;}else if(f.type==='BOOLEAN')value=value==='true';else if(f.type.startsWith('INTEGER'))value=Number(value);else if(f.type.startsWith('NUMERIC'))value=Number(value);body[f.name]=value;}try{const key=state.edit?state.meta[state.resource].primary_key.map(k=>state.edit[k]).join(','):null;await api('/api/'+state.resource+(key?'/'+encodeURIComponent(key):''),{method:key?'PATCH':'POST',body:JSON.stringify(body)});el('editor').close();state.cache={};message('Registro salvo com sucesso.',true);await loadList();}catch(err){el('formError').textContent='Não foi possível salvar: '+err.message;message('Falha ao salvar o registro.');}finally{saveBtn.disabled=false;}}
async function removeRecord(row){const key=recordKey(row);if(!confirm(`Excluir o registro ${key} de ${TITLES[state.resource]}? Esta ação não pode ser desfeita.`))return;try{await api('/api/'+state.resource+'/'+encodeURIComponent(key),{method:'DELETE'});state.cache={};message('Registro excluído.',true);await loadList();}catch(err){message('Exclusão bloqueada: '+err.message);}}
async function checkHealth(){
  const dot=el('healthDot'),status=el('apiStatus');
  try{
    const response=await fetch('/health',{cache:'no-store',signal:AbortSignal.timeout(5000)});
    if(!response.ok)throw new Error('HTTP '+response.status);
    const value=await response.json();
    if(value.status!=='ok'||value.database!=='postgresql')throw new Error('Resposta inesperada');
    dot?.classList.remove('health-offline');
    if(status)status.textContent='API e PostgreSQL: OK';
  }catch(err){
    dot?.classList.add('health-offline');
    if(status)status.textContent='API indisponível';
  }
}
async function start() {
  checkHealth();
  renderNav();
  el('primaryAction').addEventListener('click', () => openEditor());
  el('search').addEventListener('input', event => {
    state.filter = event.target.value;
    drawTable();
  });
  el('prevPage').addEventListener('click', () => {
    state.offset = Math.max(0, state.offset - state.limit);
    loadList();
  });
  el('nextPage').addEventListener('click', () => {
    state.offset += state.limit;
    loadList();
  });
  el('tableBody').addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const key = button.dataset.edit ?? button.dataset.del;
    const row = state.data.find(record => recordKey(record) === key);
    if (!row) return;
    if (button.hasAttribute('data-edit')) openEditor(row);
    else removeRecord(row);
  });
  el('editorForm').addEventListener('submit', saveEditor);
  el('closeDialog').addEventListener('click', () => el('editor').close());
  el('cancelDialog').addEventListener('click', () => el('editor').close());
  el('loadRecord').addEventListener('click', loadPatient);
  el('patientSelect').addEventListener('change', resetPatient);
  el('historyPrevious').addEventListener('click', () => loadConsultationPage(consultationHistory.offset - consultationHistory.limit));
  el('historyNext').addEventListener('click', () => loadConsultationPage(consultationHistory.offset + consultationHistory.limit));
  el('menuToggle').addEventListener('click', () => el('sidebar').classList.toggle('open'));
  try {
    state.meta = await api('/api/meta');
    navigate('overview');
  } catch (error) {
    message('Servidor indisponível. Inicie o projeto pelo Docker Compose. Detalhe: ' + error.message);
  }
}

start();
