/* 마래푸중앙부동산 문자 도우미 — 계약 저장·불러오기 · 계약관리
 *
 *   SMSContracts.load()                  저장된 계약 목록 (이 기기 브라우저)
 *   SMSContracts.saveAll(list)           목록을 통째로 저장
 *   SMSContracts.upsert(list, c)         같은 단지·동·호·거래유형이면 덮어쓰기 (id·메모·완료 체크 유지)
 *   SMSContracts.removeById(list, id)    한 건 지우기
 *   SMSContracts.fromTemplate(id, data)  지금 화면(t8·t10)의 입력값 → 계약 한 건
 *   SMSContracts.applyToData(data, id, c) 저장된 계약 → 그 템플릿 입력값에 채우기
 *   SMSContracts.titleOf(c)              '105동 901호 · 매매 24억'
 *   SMSContracts.scheduleOf(c)           계약의 약정·계약·1차/2차 중도금·잔금 일정
 *   SMSContracts.summaryOf(c)            계약금·중도금·잔금 요약
 *   SMSContracts.dday(date, now)         'D-3' · 'D-day' · 'D+2'
 *
 * 서버 없음 — 계약 내용은 이 기기 브라우저(localStorage)에만 저장한다.
 */
(function (global) {
  'use strict';

  var C = global.SMSCore;
  var KEY = 'sms_helper_saved_contracts_v1';

  // 지급 일정 항목 — 문자(templates.js)와 같은 이름·순서
  var PAY_DEFS = [
    { key: 'yakjeong', label: '약정금' },
    { key: 'jeong', label: '가계약금' },
    { key: 'gyeyak', label: '계약금' },
    { key: 'jung', label: '중도금' },
    { key: 'jan', label: '잔금' }
  ];
  var TRADES = ['매매', '전세', '월세'];

  /* ---------------- 값 다듬기 ---------------- */
  function str(v, max) {
    var s = String(v == null ? '' : v).replace(/\s+/g, ' ').trim();
    return max && s.length > max ? s.slice(0, max).trim() : s;
  }
  // 만 원 단위 금액 — 저장값은 숫자, 화면에서 친 '24,000' 같은 글자도 받는다
  function manOf(v) {
    if (v == null || v === '') return '';
    if (typeof v === 'number') return isFinite(v) ? Math.round(v) : '';
    var dg = String(v).replace(/[^0-9]/g, '');
    if (!dg) return '';
    var n = Number(dg);
    return isNaN(n) ? '' : n;
  }
  function dateOf(v) {
    if (!v || !v.date) return null;
    var d = String(v.date);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return null;
    var h = (v.hour == null || v.hour === '') ? null : Number(v.hour);
    var m = (v.min == null || v.min === '') ? 0 : Number(v.min);
    return { date: d, hour: (h == null || isNaN(h)) ? null : h, min: isNaN(m) ? 0 : m };
  }
  function cloneDate(v) {
    var d = dateOf(v);
    return d ? { date: d.date, hour: d.hour, min: d.min } : null;
  }
  function tradeOf(v) {
    var s = str(v);
    return TRADES.indexOf(s) !== -1 ? s : '매매';
  }
  function idOf() {
    return 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  }

  /* ---------------- 저장소 ---------------- */
  function storage() {
    try { return global.localStorage || null; } catch (e) { return null; }
  }

  function normalize(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var c = {
      id: str(raw.id, 40) || idOf(),
      complex: str(raw.complex, 40),
      dong: str(raw.dong, 10),
      ho: str(raw.ho, 10),
      dongMode: 'dong',
      hoMode: 'ho',
      trade: tradeOf(raw.trade),
      amount: manOf(raw.amount),
      deposit: manOf(raw.deposit),
      rent: manOf(raw.rent),
      account: str(raw.account, 80),
      memo: str(raw.memo, 80),
      kind: str(raw.kind, 10),
      pay: {},
      done: {},
      createdAt: Number(raw.createdAt) || Date.now(),
      updatedAt: Number(raw.updatedAt) || Number(raw.createdAt) || Date.now()
    };
    var pay = (raw.pay && typeof raw.pay === 'object') ? raw.pay : {};
    PAY_DEFS.forEach(function (def) {
      var list = Array.isArray(pay[def.key]) ? pay[def.key] : [];
      var parts = [];
      list.forEach(function (p) {
        if (!p || typeof p !== 'object') { parts.push(null); return; }
        parts.push({ amount: manOf(p.amount), date: dateOf(p.date) });
      });
      // 뒤쪽 빈 차수는 버린다 (1차 자리는 차수 번호를 지키려고 남긴다)
      var last = -1;
      parts.forEach(function (p, i) {
        if (p && (p.amount !== '' || p.date)) last = i;
      });
      if (last >= 0) c.pay[def.key] = parts.slice(0, last + 1).map(function (p) {
        return p || { amount: '', date: null };
      });
    });
    var done = (raw.done && typeof raw.done === 'object') ? raw.done : {};
    Object.keys(done).forEach(function (k) {
      if (done[k]) c.done[k] = true;
    });
    return c;
  }

  function load() {
    var s = storage();
    if (!s) return [];
    var raw = null;
    try { raw = s.getItem(KEY); } catch (e) { return []; }
    if (!raw) return [];
    var parsed = null;
    try { parsed = JSON.parse(raw); } catch (e) { return []; }
    var list = Array.isArray(parsed) ? parsed
      : (parsed && Array.isArray(parsed.list) ? parsed.list : []);
    var out = [];
    var seen = {};
    list.forEach(function (item) {
      var c = normalize(item);
      if (!c || seen[c.id]) return;
      seen[c.id] = true;
      out.push(c);
    });
    return out;
  }

  function saveAll(list) {
    var s = storage();
    if (!s) return false;
    try {
      s.setItem(KEY, JSON.stringify({ v: 1, list: Array.isArray(list) ? list : [] }));
      return true;
    } catch (e) {
      return false;
    }
  }

  // 같은 계약인지 — 같은 단지·동·호·거래유형이면 같은 건으로 본다
  function keyOf(c) {
    return [str(c && c.complex), C.digits(c && c.dong), C.digits(c && c.ho), tradeOf(c && c.trade)].join('|');
  }

  function findById(list, id) {
    for (var i = 0; i < (list || []).length; i++) {
      if (list[i].id === id) return list[i];
    }
    return null;
  }

  // 저장 — 같은 건이 있으면 그 자리에서 고치고(메모·완료 체크는 남긴다), 없으면 새로 넣는다
  function upsert(list, incoming) {
    var src = normalize(incoming);
    if (!src) return { list: list || [], item: null, created: false, replaced: false };
    var out = (list || []).slice();
    var idx = -1;
    for (var i = 0; i < out.length; i++) {
      if ((src.id && out[i].id === src.id) || keyOf(out[i]) === keyOf(src)) { idx = i; break; }
    }
    var item;
    if (idx === -1) {
      src.id = src.id || idOf();
      src.createdAt = src.updatedAt = Date.now();
      out.unshift(src);
      item = src;
      return { list: out, item: item, created: true, replaced: false };
    }
    var old = out[idx];
    item = normalize(Object.assign({}, src, {
      id: old.id,
      createdAt: old.createdAt,
      updatedAt: Date.now(),
      memo: src.memo || old.memo,
      kind: src.kind || old.kind,
      // 일정 완료 체크는 그대로 남긴다 (날짜가 바뀐 차수만 새로)
      done: old.done
    }));
    // 날짜가 바뀐 차수의 완료 체크는 지운다 — 예전 날짜 기준의 체크라 의미가 없다
    Object.keys(old.done || {}).forEach(function (k) {
      var p = String(k).split(':');
      var parts = item.pay[p[0]] || [];
      var before = (old.pay[p[0]] || [])[Number(p[1])];
      var after = parts[Number(p[1])];
      var d1 = before && before.date ? before.date.date : '';
      var d2 = after && after.date ? after.date.date : '';
      if (d1 !== d2) delete item.done[k];
    });
    out[idx] = item;
    return { list: out, item: item, created: false, replaced: true };
  }

  function removeById(list, id) {
    return (list || []).filter(function (c) { return c.id !== id; });
  }

  /* ---------------- 화면 입력값 ↔ 계약 ---------------- */
  function suffixOf(tid) { return tid === 't8' ? 'Amount' : ''; }

  function tradeOfProp(prop) {
    var t = str(prop && prop.trade);
    return TRADES.indexOf(t) !== -1 ? t : '매매';
  }

  // 지금 화면의 입력값으로 계약 한 건 만들기 (저장 전 초안)
  function fromTemplate(tid, data) {
    var suffix = suffixOf(tid);
    var d = data || {};
    var prop = (d.prop && typeof d.prop === 'object') ? d.prop : {};
    var c = {
      id: '',
      complex: str(prop.complex, 40),
      dong: str(prop.dong, 10),
      ho: str(prop.ho, 10),
      dongMode: 'dong',
      hoMode: 'ho',
      trade: tradeOfProp(prop),
      amount: manOf(prop.amount),
      deposit: manOf(prop.deposit),
      rent: manOf(prop.rent),
      account: str(d.account, 80),
      memo: '',
      kind: str(d.kind, 10),
      pay: {},
      done: {},
      createdAt: 0,
      updatedAt: 0
    };
    PAY_DEFS.forEach(function (def) {
      var parts = [];
      var first = {
        amount: manOf(d[def.key + suffix]),
        date: dateOf(d[def.key + 'Date'])
      };
      parts.push(first);
      var extra = (d.payExtra && Array.isArray(d.payExtra[def.key])) ? d.payExtra[def.key] : [];
      extra.forEach(function (p) {
        parts.push({ amount: manOf(p && p.amount), date: dateOf(p && p.date) });
      });
      var last = -1;
      parts.forEach(function (p, i) {
        if (p.amount !== '' || p.date) last = i;
      });
      if (last >= 0) c.pay[def.key] = parts.slice(0, last + 1);
    });
    return c;
  }

  function hasContent(c) {
    if (!c) return false;
    var price = c.trade === '월세' ? c.deposit : c.amount;
    var anyPay = PAY_DEFS.some(function (def) { return (c.pay[def.key] || []).length > 0; });
    return !!(c.dong || c.ho || price !== '' || c.account || anyPay);
  }

  // 저장된 계약을 그 템플릿(t8·t10)의 입력값에 채운다 — 지급 일정은 통째로 갈아 끼운다
  function applyToData(data, tid, c) {
    var suffix = suffixOf(tid);
    var d = data || {};
    var contract = normalize(c);
    if (!contract) return d;
    d.prop = {
      complex: contract.complex,
      dong: contract.dong,
      ho: contract.ho,
      dongMode: 'dong',
      hoMode: 'ho',
      trade: contract.trade,
      amount: contract.trade === '월세' ? '' : contract.amount,
      deposit: contract.trade === '월세' ? contract.deposit : '',
      rent: contract.trade === '월세' ? contract.rent : '',
      price: ''
    };
    d.trade = contract.trade;
    d.account = contract.account || '';
    PAY_DEFS.forEach(function (def) {
      delete d[def.key + suffix];
      delete d[def.key + 'Date'];
    });
    delete d.payExtra;
    PAY_DEFS.forEach(function (def) {
      var parts = contract.pay[def.key] || [];
      if (!parts.length) return;
      var ex = null;
      parts.forEach(function (p, i) {
        if (!p) return;
        if (i === 0) {
          if (p.amount !== '') d[def.key + suffix] = p.amount;
          if (p.date) d[def.key + 'Date'] = cloneDate(p.date);
          return;
        }
        d.payExtra = d.payExtra || {};
        ex = d.payExtra[def.key] = Array.isArray(d.payExtra[def.key]) ? d.payExtra[def.key] : [];
        while (ex.length < i) ex.push({ amount: '', date: null });
        ex[i - 1].amount = p.amount === '' ? '' : p.amount;
        ex[i - 1].date = cloneDate(p.date);
      });
    });
    return d;
  }

  // 그 계약의 일정 단계가 이 템플릿에서 고를 수 있는 갈래인지 (11번: 가계약·약정·계약 / 12번: 약정·계약·중도금·잔금)
  function kindsFor(tid, trade) {
    var rent = trade === '전세' || trade === '월세';
    if (tid === 't8') return rent ? ['가계약', '계약'] : ['가계약', '약정', '계약'];
    return rent ? ['계약', '중도금', '잔금'] : ['약정', '계약', '중도금', '잔금'];
  }
  // 지급 일정 항목 → 12번 일정 갈래 (가계약금은 계약일에 함께 넣는다)
  function stepOf(key) {
    if (key === 'yakjeong') return '약정';
    if (key === 'gyeyak' || key === 'jeong') return '계약';
    if (key === 'jung') return '중도금';
    return '잔금';
  }
  function kindFor(tid, trade, key) {
    var want = stepOf(key);
    var list = kindsFor(tid, trade);
    return list.indexOf(want) !== -1 ? want : list[0];
  }

  /* ---------------- 화면에 보여 줄 글 ---------------- */
  function unitLabel(c) {
    var parts = [];
    if (c && c.dong) parts.push(c.dong + '동');
    if (c && c.ho) parts.push(c.ho + '호');
    if (parts.length) return parts.join(' ');
    if (c && c.complex) return c.complex;
    return '(매물)';
  }

  function priceLabel(c) {
    var man = c && c.trade === '월세' ? c.deposit : (c && c.amount);
    var head = (man === '' || man == null) ? '' : C.koreanAmount(Number(man) * 10000, { omitWon: true });
    if (c && c.trade === '월세') {
      var rent = (c.rent === '' || c.rent == null) ? '' : C.group(Number(c.rent)) + '만';
      if (!head && !rent) return '';
      return (head || '-') + (rent ? '/' + rent : '');
    }
    return head;
  }

  function titleOf(c) {
    var price = priceLabel(c);
    return unitLabel(c) + ' · ' + tradeOf(c && c.trade) + (price ? ' ' + price : '');
  }

  // 계약금·중도금·잔금 요약 — 잔금은 비어 있으면 기준금액에서 계산해 준다
  function summaryOf(c) {
    var cc = c || {};
    var sum = {};
    PAY_DEFS.forEach(function (def) {
      var list = cc.pay[def.key] || [];
      var total = 0, any = false;
      list.forEach(function (p) {
        if (p && p.amount !== '') { total += Number(p.amount); any = true; }
      });
      sum[def.key] = any ? total : null;
    });
    var base = Number(cc.trade === '월세' ? cc.deposit : cc.amount);
    var out = [];
    ['gyeyak', 'jung', 'jan'].forEach(function (key) {
      var def = PAY_DEFS.filter(function (x) { return x.key === key; })[0];
      var man = sum[key];
      var auto = false;
      if (key === 'jan' && man == null && base > 0) {
        var jt = base - (sum.gyeyak || 0) - (sum.jung || 0);
        if (jt > 0) { man = jt; auto = true; }
      }
      if (man == null) return;
      out.push({ key: key, label: def.label, man: man, auto: auto });
    });
    return out;
  }

  // 계약의 일정 목록 — 날짜가 있는 차수만. 약정 → 계약 → 중도금 → 잔금 순서
  function scheduleOf(c) {
    var out = [];
    if (!c) return out;
    PAY_DEFS.forEach(function (def) {
      var parts = c.pay[def.key] || [];
      var n = parts.length;
      parts.forEach(function (p, i) {
        if (!p || !p.date) return;
        out.push({
          id: c.id,
          key: def.key,
          idx: i,
          label: def.label + (n > 1 ? ' ' + (i + 1) + '차' : ''),
          shortLabel: def.label,
          amount: p.amount,
          date: p.date,
          done: !!c.done[def.key + ':' + i]
        });
      });
    });
    return out;
  }

  function dayDiff(dateValue, now) {
    var d = C.parseDateValue(dateValue);
    if (!d) return null;
    var t = now || new Date();
    var a = new Date(t.getFullYear(), t.getMonth(), t.getDate());
    var b = new Date(d.y, d.m - 1, d.d);
    return Math.round((b.getTime() - a.getTime()) / 86400000);
  }

  function dday(dateValue, now) {
    var n = dayDiff(dateValue, now);
    if (n == null) return '';
    if (n === 0) return 'D-day';
    return n > 0 ? 'D-' + n : 'D+' + Math.abs(n);
  }

  // 다음에 챙길 일정 — 오늘 이후(완료 안 한) 것 중 가장 가까운 날짜
  function nextOf(c, now) {
    var list = scheduleOf(c).filter(function (e) { return !e.done; });
    var upcoming = [], past = [];
    list.forEach(function (e) {
      var diff = dayDiff(e.date, now);
      if (diff == null) return;
      (diff >= 0 ? upcoming : past).push(e);
    });
    upcoming.sort(function (a, b) { return String(a.date.date).localeCompare(String(b.date.date)); });
    if (upcoming.length) return upcoming[0];
    past.sort(function (a, b) { return String(b.date.date).localeCompare(String(a.date.date)); });
    return past[0] || null;
  }

  global.SMSContracts = {
    KEY: KEY,
    PAY_DEFS: PAY_DEFS,
    load: load,
    saveAll: saveAll,
    normalize: normalize,
    keyOf: keyOf,
    findById: findById,
    upsert: upsert,
    removeById: removeById,
    fromTemplate: fromTemplate,
    applyToData: applyToData,
    hasContent: hasContent,
    kindsFor: kindsFor,
    stepOf: stepOf,
    kindFor: kindFor,
    unitLabel: unitLabel,
    priceLabel: priceLabel,
    titleOf: titleOf,
    summaryOf: summaryOf,
    scheduleOf: scheduleOf,
    dayDiff: dayDiff,
    dday: dday,
    nextOf: nextOf
  };
})(typeof window !== 'undefined' ? window : globalThis);
