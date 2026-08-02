(function(){
  const style=document.createElement('style');
  style.textContent='.nav-group.expanded .nav-subnav{max-height:none!important;overflow:visible!important}.nav-group:not(.expanded) .nav-subnav{max-height:0!important;overflow:hidden!important}.workflow-item{grid-template-columns:minmax(180px,1fr) minmax(150px,1fr) minmax(220px,2fr) auto}.workflow-to{display:grid;gap:4px}.workflow-to small{color:#73808c;font-size:10px;font-weight:800;letter-spacing:.08em}.workflow-to strong{font-size:13px}';
  document.head.appendChild(style);
  const subnav=document.querySelector('.nav-subnav');
  const production=document.querySelector('[data-view="production"]');
  if(subnav&&production)subnav.appendChild(production);
  window.loadStatusOrders=async function(){
    const rows=await api('/api/orders');
    const q=($('#statusSearch')?.value||'').toLowerCase();
    const filtered=rows.filter(x=>!q||[x.order_id,x.customer_name,x.orderer_group,x.product_name,x.recipient_name,x.delivery_address].join(' ').toLowerCase().includes(q));
    const counts={}; rows.forEach(x=>counts[x.status]=(counts[x.status]||0)+1);
    $('#orderSummary').innerHTML=Object.entries(counts).map(([k,v])=>`<span>${esc(k)} <b>${v}</b></span>`).join('');
    const full=await Promise.all(filtered.map(x=>api(`/api/orders/${encodeURIComponent(x.order_id)}`)));
    $('#statusOrderList').innerHTML=full.map(o=>`<article class="workflow-order-card"><div class="workflow-order-top"><span class="workflow-order-id">${esc(o.order_id)}</span><span class="badge">${esc(o.status)}</span></div><div class="workflow-from"><small>FROM</small><strong>${esc(o.orderer_name||o.customer_name||'-')}</strong><span>${esc(o.orderer_group||'주문자')} · ${esc(o.orderer_mobile_phone||'')}</span></div><div class="workflow-items">${o.items.map(item=>`<div class="workflow-item"><div class="workflow-to"><small>TO</small><strong>${esc(item.recipient_name||'-')}</strong><span>${esc(item.recipient_group||'')} · ${esc(item.recipient_mobile_phone||'')}</span></div><strong>🌸 ${esc(item.product_name||'-')}</strong><span>📍 ${esc(item.delivery_address||'-')} ${esc(item.delivery_detail_address||'')}</span><em>${Number(item.quantity||0)}개 · ${esc(item.requested_delivery_at||o.delivery_date||'-')}</em></div>`).join('')}</div></article>`).join('')||'<div class=empty>주문이 없습니다.</div>';
  };
  if($('#statusSearch'))$('#statusSearch').oninput=loadStatusOrders;
  loadStatusOrders();
})();
