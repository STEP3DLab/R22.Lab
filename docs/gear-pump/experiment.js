(() => {
  'use strict';
  const data = window.R22Measurements;
  if (!data) return;
  const el = id => document.getElementById(id);
  const caseButtons = [...el('cases').querySelectorAll('button')];
  const stateNames = {
    'К53': {I:'Исходный насос', II:'Число зубьев', III:'Ширину шестерни', IV:'Только прокладку', V:'Все три параметра'},
    'К71': {I:'0,40 мм', VI:'0,50 мм', VII:'0,55 мм', IV:'0,65 мм'}
  };
  const why = {
    'К53': {
      I:'При исходных размерах оба слагаемых ошибки равны нулю. Попробуйте изменить один параметр.',
      II:'Изменилось число зубьев. Ошибка этой модели затрагивает ширину и прокладку, поэтому здесь она скрыта.',
      III:'Ширина выросла с 10 до 12 мм. Глубина контрольного корпуса выросла на 0,25 мм сверх требуемой.',
      IV:'Толщина выросла с 0,40 до 0,65 мм. Шестерня вошла в крышку на 0,15 мм. Объём пересечения двух тел в FreeCAD — 128,73 мм³.',
      V:'В глубине корпуса лишние +0,25 и −0,25 мм взаимно компенсировались. Выберите «Только прокладку».'
    },
    'К71': {
      I:'0,40 мм есть в каталоге модели. Глубины эталона и К71 совпали. Проверьте толщину между двумя каталожными размерами.',
      VI:'Для толщины 0,50 мм модель выбрала ближайшие каталожные 0,40 мм. Расточка оказалась на 0,10 мм глубже требуемой.',
      VII:'Для толщины 0,55 мм модель выбрала каталожные 0,65 мм. Верхняя грань шестерни дошла до крышки.',
      IV:'Второй каталожный размер также проходит проверку. У двух промежуточных толщин результат другой.'
    }
  };
  const format = n => Number(n).toFixed(2).replace('.',',').replace('-','−');
  const floorY = 61;
  const unitsPerMillimetre = 120;
  const drawings = Object.fromEntries(
    [...document.querySelectorAll('[data-section]')].map(svg => {
      const parts = Object.fromEntries([...svg.querySelectorAll('[data-part]')].map(node => [node.dataset.part, node]));
      return [svg.dataset.section, parts];
    })
  );
  function drawSection(parts, clearance) {
    const lidY = floorY - clearance * unitsPerMillimetre;
    const intersection = Math.max(0, lidY - floorY);
    parts.lid.setAttribute('height', String(lidY - 4));
    parts.edge.setAttribute('d', 'M6 '+lidY+'H166');
    parts.dimension.setAttribute('d', 'M171 '+lidY+'H183M177 '+lidY+'V'+floorY+'M171 '+floorY+'H183');
    parts.intersection.setAttribute('height', String(intersection));
    parts.hatching.setAttribute('height', String(intersection));
    parts.contact.setAttribute('visibility', clearance === 0 ? 'visible' : 'hidden');
  }
  const verdicts = {
    interference: 'Шестерня пересекает крышку',
    contact: 'Номинальный зазор исчерпан',
    excess: 'Зазор вышел за допуск',
    pass: 'Обе модели выдержали проверку'
  };
  function clearanceStatus(gap) {
    if (gap < 0) return 'interference';
    if (gap === 0) return 'contact';
    return gap < .08 || gap > .12 ? 'excess' : 'pass';
  }
  let activeCase = 'К53', activeState = 'V';
  function show() {
    const pair = data[activeCase][activeState], reference=pair.ref, model=pair.test;
    el('ref-value').textContent=format(reference.gap);
    el('model-value').textContent=format(model.gap);
    el('model-label').textContent='Модель '+activeCase;
    el('inputs').textContent='z = '+model.z+'  ·  b = '+format(model.b)+' мм  ·  g = '+format(model.g)+' мм';
    drawSection(drawings.ref, reference.gap);
    drawSection(drawings.model, model.gap);
    const status = clearanceStatus(model.gap);
    el('readout').dataset.status = status;
    el('extra-key').hidden = status !== 'contact' && status !== 'interference';
    el('extra-label').textContent = status === 'contact' ? 'Касание' : 'Пересечение';
    el('spoken').textContent = 'Торцевой зазор. Эталон А: '+format(reference.gap)+' мм. Модель '+activeCase+': '+format(model.gap)+' мм.';
    el('verdict').textContent = verdicts[status];
    el('why').textContent=why[activeCase][activeState];
    for(const btn of el('states').querySelectorAll('button')) btn.setAttribute('aria-pressed',String(btn.dataset.state===activeState));
  }
  function chooseCase(name) {
    activeCase=name; activeState=name==='К53'?'V':'I';
    for(const btn of caseButtons) btn.setAttribute('aria-pressed',String(btn.dataset.case===name));
    el('condition-title').textContent=name==='К53'?'Что изменить в исходном насосе?':'Какую толщину прокладки поставить?';
    const controls=[];
    for(const [state,label] of Object.entries(stateNames[name])) {
      const button=document.createElement('button');
      button.type='button'; button.dataset.state=state; button.textContent=label;
      button.addEventListener('click',()=>{activeState=state;show();});
      controls.push(button);
    }
    el('states').replaceChildren(...controls);show();
  }
  for(const btn of caseButtons) btn.addEventListener('click',()=>chooseCase(btn.dataset.case));
  chooseCase(activeCase);
})();
