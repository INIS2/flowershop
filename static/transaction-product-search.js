(function(){
  const form=document.querySelector('#transactionForm');if(!form)return;
  const list=document.createElement('datalist');list.id='transactionProductCatalog';document.body.appendChild(list);
  let products=[];
  const decorate=()=>form.querySelectorAll('[data-field="item_name"]').forEach(input=>{input.setAttribute('list',list.id);if(input.dataset.productReady)return;input.dataset.productReady='Y';const hidden=document.createElement('input');hidden.type='hidden';hidden.dataset.field='product_id';input.parentElement.appendChild(hidden);input.addEventListener('change',()=>{const product=products.find(x=>x.product_name===input.value||x.product_code===input.value);if(product){hidden.value=product.product_id;const price=input.closest('tr').querySelector('[data-field="unit_price"]');if(price&&!Number(price.value))price.value=product.cost_price||0;input.closest('tr').querySelector('[data-field="specification"]').value=product.product_code||'';input.dispatchEvent(new Event('input',{bubbles:true}))}})});
  api('/api/products').then(rows=>{products=rows;list.innerHTML=rows.map(x=>`<option value="${esc(x.product_name)}">${esc(x.product_code)} · ${esc(x.composed_yn==='Y'?x.composition_text:(x.category_name||'개별상품'))}</option>`).join('');decorate()});
  const add=document.querySelector('#addTransactionItem');if(add){const original=add.onclick;add.onclick=()=>{original();decorate()}}
})();
