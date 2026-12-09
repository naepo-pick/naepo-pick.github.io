/* 내포픽 — vanilla JS, no build step */
(() => {
  'use strict';

  window.__NAEPO_ERRORS = [];
  window.addEventListener('error', (e) => {
    window.__NAEPO_ERRORS.push(String(e.message || e.error || 'error'));
  });
  window.addEventListener('unhandledrejection', (e) => {
    window.__NAEPO_ERRORS.push('promise: ' + String(e.reason && e.reason.message || e.reason));
  });

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const won = (n) => Number(n).toLocaleString('ko-KR') + '원';
  const DAY_KEYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
  const DAY_KR = { sun: '일', mon: '월', tue: '화', wed: '수', thu: '목', fri: '금', sat: '토' };
  const DAY_ORDER = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];
  const EN_DAY = { Sun: 'sun', Mon: 'mon', Tue: 'tue', Wed: 'wed', Thu: 'thu', Fri: 'fri', Sat: 'sat' };
  const CATS = [
    { key: 'all', label: '전체', emoji: '✨' },
    { key: 'food', label: '식당·맛집', emoji: '🍚' },
    { key: 'cafe', label: '카페', emoji: '☕' },
    { key: 'bar', label: '술집·야식', emoji: '🍻' },
    { key: 'medical', label: '병의원', emoji: '🏥' },
    { key: 'pharmacy', label: '약국', emoji: '💊' },
    { key: 'mart', label: '마트·시장', emoji: '🛒' },
    { key: 'outing', label: '아이랑·나들이', emoji: '🎡' },
    { key: 'life', label: '생활·행정', emoji: '🏛️' }
  ];
  const CAT = Object.fromEntries(CATS.map((c) => [c.key, c]));
  const REGIONS = [
    { key: 'all', label: '전체' },
    { key: 'naepo', label: '내포신도시' },
    { key: 'hongseong', label: '홍성읍' },
    { key: 'yesan', label: '예산읍' }
  ];
  const REGION = Object.fromEntries(REGIONS.map((r) => [r.key, r.label]));
  const PROVINCES = [
    { key: 'all', label: '전체' },
    { key: 'chungnam', label: '충남' },
    { key: 'seoul', label: '서울' },
    { key: 'gyeonggi', label: '경기' },
    { key: 'incheon', label: '인천' },
    { key: 'chungbuk', label: '충북' },
    { key: 'daejeon', label: '대전' },
    { key: 'sejong', label: '세종' },
    { key: 'gangwon', label: '강원' },
    { key: 'jeonbuk', label: '전북' },
    { key: 'jeonnam', label: '전남' },
    { key: 'gwangju', label: '광주' },
    { key: 'gyeongbuk', label: '경북' },
    { key: 'daegu', label: '대구' },
    { key: 'gyeongnam', label: '경남' },
    { key: 'busan', label: '부산' },
    { key: 'ulsan', label: '울산' },
    { key: 'jeju', label: '제주' }
  ];
  const PROVINCE = Object.fromEntries(PROVINCES.map((p) => [p.key, p.label]));
  const DEAL_CATS = [
    { key: 'all', label: '전체', emoji: '✨' },
    { key: 'living', label: '생필품', emoji: '🧴' },
    { key: 'food', label: '식품', emoji: '🍜' },
    { key: 'baby', label: '육아·키즈', emoji: '🧸' },
    { key: 'appliance', label: '생활가전', emoji: '🔌' }
  ];
  const DEAL_CAT = Object.fromEntries(DEAL_CATS.map((c) => [c.key, c]));
  const DEAL_SORTS = [
    { key: 'pick', label: '추천순' },
    { key: 'discount', label: '할인율순' },
    { key: 'price', label: '낮은가격순' }
  ];
  const BUS_GROUPS = [
    { key: 'all', label: '전체', emoji: '🚌' },
    { key: 'circle', label: '내포 순환', emoji: '🔁' },
    { key: 'hongseong', label: '홍성', emoji: '🚌' },
    { key: 'station', label: '홍성역·산단', emoji: '🚏' },
    { key: 'north', label: '홍북·덕산', emoji: '⛰️' },
    { key: 'yesan', label: '예산', emoji: '🌾' },
    { key: 'intercity', label: '시외', emoji: '🚍' },
    { key: 'call', label: '문의', emoji: '☎️' }
  ];
  const FEST_REGIONS = [
    { key: 'all', label: '전체', emoji: '✨' },
    { key: 'chungnam', label: '충남·내포', emoji: '🏞️' },
    { key: 'sudogwon', label: '수도권', emoji: '🏙️' },
    { key: 'gangwon', label: '강원', emoji: '⛄' },
    { key: 'chungcheong', label: '충청', emoji: '🌰' },
    { key: 'jeolla', label: '전라', emoji: '🌅' },
    { key: 'gyeongsang', label: '경상·제주', emoji: '🌊' }
  ];
  const FEST_GROUP = {
    chungnam: 'chungnam', chungbuk: 'chungcheong',
    seoul: 'sudogwon', gyeonggi: 'sudogwon', incheon: 'sudogwon',
    gangwon: 'gangwon',
    daejeon: 'chungcheong', sejong: 'chungcheong',
    jeonbuk: 'jeolla', jeonnam: 'jeolla', gwangju: 'jeolla',
    gyeongbuk: 'gyeongsang', daegu: 'gyeongsang', gyeongnam: 'gyeongsang',
    busan: 'gyeongsang', ulsan: 'gyeongsang', jeju: 'gyeongsang'
  };
  const FEST_KIND = {
    '빛': '✨', '크리스마스': '🎄', '눈·얼음': '⛄', '해맞이': '🌅', '먹거리': '🍎', '전통': '🥁', '가족': '👨‍👩‍👧', '문화': '🎭'
  };
  const BENEFIT_CATS = [
    { key: 'all', label: '전체', emoji: '✨' },
    { key: 'chungnam', label: '충남·내포', emoji: '🏙️' },
    { key: 'delivery', label: '배달앱', emoji: '🛵' },
    { key: 'franchise', label: '프랜차이즈', emoji: '🍔' },
    { key: 'telecom', label: '통신사', emoji: '📱' },
    { key: 'oliveyoung', label: '올리브영', emoji: '💄' },
    { key: 'cvs', label: '편의점', emoji: '🏪' }
  ];
  const CAT_EMOJI = { food: '🍚', cafe: '☕', bar: '🍻', medical: '🏥', pharmacy: '💊', mart: '🛒', outing: '🎡', life: '🏛️' };
  const EAT_CATS = ['food', 'cafe', 'bar'];
  const FAV_KEY = 'naepo-tongki-favs-v1';
  const BUS_FAV_KEY = 'naepo-tongki-bus-favs-v1';
  const GAS_PRODUCTS = [
    { key: 'gasoline', label: '휘발유', emoji: '⛽', short: '휘발유' },
    { key: 'diesel', label: '경유', emoji: '🚚', short: '경유' },
    { key: 'premium', label: '고급휘발유', emoji: '💎', short: '고급' },
    { key: 'lpg', label: 'LPG', emoji: '🟠', short: 'LPG' },
    { key: 'ev', label: '전기차', emoji: '⚡', short: '전기차', ev: true },
    { key: 'h2', label: '수소', emoji: '💧', short: '수소', h2: true }
  ];
  const GAS_PRODUCT = Object.fromEntries(GAS_PRODUCTS.map((p) => [p.key, p]));
  const MED_DEPTS = [
    { key: 'all', label: '전체 과', emoji: '🏥' },
    { key: 'peds', label: '소아과', emoji: '👶' },
    { key: 'internal', label: '내과', emoji: '🩺' },
    { key: 'ent', label: '이비인후과', emoji: '👂' },
    { key: 'derm', label: '피부과', emoji: '✨' },
    { key: 'ortho', label: '정형·재활', emoji: '🦴' },
    { key: 'dental', label: '치과', emoji: '🦷' },
    { key: 'hanbang', label: '한의원', emoji: '🌿' },
    { key: 'eye', label: '안과', emoji: '👁️' },
    { key: 'obgyn', label: '산부인과', emoji: '🤱' },
    { key: 'fm_surg', label: '가정의학·외과', emoji: '🩹' },
    { key: 'general', label: '종합병원', emoji: '🏨' }
  ];
  const MED_DEPT = Object.fromEntries(MED_DEPTS.map((d) => [d.key, d.label]));

  const state = {
    tab: 'home', q: '', region: 'all', cat: 'all', sort: 'pick',
    openOnly: false, favOnly: false, late: false, newsFilter: 'all',
    docdoc: false, infant: false, flu: false, medDept: 'all',
    province: 'all', dealCat: 'all', dealSort: 'discount', busGroup: 'all', busQ: '',
    festRegion: 'all', festOngoing: false, benefitCat: 'all',
    gasProduct: 'gasoline', gasGu: 'all', gasLimit: 40, gasRadius: 0,
    geo: null, geoAsked: false, listLimit: 36
  };
  const LIST_STEP = 40;
  function resetLimit() { state.listLimit = 36; }

  let DATA = null;
  let favs = new Set();
  try { favs = new Set(JSON.parse(localStorage.getItem(FAV_KEY) || '[]')); } catch (e) { favs = new Set(); }
  let busFavs = new Set();
  try { busFavs = new Set(JSON.parse(localStorage.getItem(BUS_FAV_KEY) || '[]').map(String)); } catch (e) { busFavs = new Set(); }

  /* ── time in KST ── */
  function nowKST() {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: 'Asia/Seoul', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
    }).formatToParts(new Date());
    const get = (t) => (parts.find((p) => p.type === t) || {}).value;
    const day = EN_DAY[get('weekday')] || 'mon';
    const hh = Number(get('hour')) % 24;
    const mm = Number(get('minute'));
    const dParts = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'long', day: 'numeric' }).format(new Date());
    const wParts = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', weekday: 'long' }).format(new Date());
    return { day, minutes: hh * 60 + mm, hh, mm, dateText: `${dParts} ${wParts}`, clock: `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}` };
  }
  const toMin = (t) => { const [h, m] = String(t).split(':').map(Number); return h * 60 + m; };

  function closeText(t) {
    const m = toMin(t);
    if (m < 6 * 60) return `새벽 ${t}`;
    if (m < 12 * 60) return `오전 ${t}`;
    if (m === 12 * 60) return '낮 12:00';
    return `오후 ${t}`;
  }

  function statusOf(p, now) {
    now = now || nowKST();
    const visit = p.cat === 'outing';
    const care = p.cat === 'medical' || p.cat === 'pharmacy';
    const eat = EAT_CATS.includes(p.cat);
    const openLabel = visit ? '지금 관람 가능' : p.cat === 'medical' ? '지금 진료 중' : '지금 영업 중';
    const closeLabel = visit ? '관람 종료' : care ? '진료 종료' : '영업 종료';
    if (p.always) return { key: 'always', label: visit ? '상시 개방' : (care ? '24시간 진료' : '24시간 영업 중'), detail: '' };
    if (!p.hours) {
      if (p.emergency) return { key: 'er', label: '응급실 24시', detail: '외래는 전화 확인' };
      if (visit) return { key: 'unknown', label: '시간 확인', detail: p.hoursNote ? '' : '' };
      return { key: 'unknown', label: eat ? '영업시간 확인' : '시간 확인', detail: '' };
    }
    const prevDay = DAY_KEYS[(DAY_KEYS.indexOf(now.day) + 6) % 7];
    const prev = p.hours[prevDay];
    if (prev && prev.length >= 2) {
      const po = toMin(prev[0]), pc = toMin(prev[1]);
      if (pc <= po && now.minutes < pc) {
        return { key: 'open', label: openLabel, detail: `${closeText(prev[1])}까지`, overnight: true };
      }
    }
    const d = p.hours[now.day];
    if (!d) return { key: 'unknown', label: '시간 확인', detail: '' };
    if (!d.length) {
      if (p.emergency) return { key: 'er', label: '응급실 24시', detail: '외래 휴진' };
      return { key: 'off', label: visit ? '오늘 휴무' : '오늘 휴무', detail: '' };
    }
    const [o, c, bs, be] = d;
    const om = toMin(o), cm = toMin(c);
    const overnight = cm <= om;
    if (overnight) {
      if (now.minutes >= om) {
        if (bs && be && now.minutes >= toMin(bs) && now.minutes < toMin(be)) return { key: 'break', label: '점심시간', detail: `${be}부터` };
        return { key: 'open', label: openLabel, detail: `${closeText(c)}까지`, overnight: true };
      }
      if (p.emergency) return { key: 'er', label: '응급실 24시', detail: '외래 진료 종료' };
      return { key: 'before', label: `${o} 오픈`, detail: '' };
    }
    if (now.minutes < om) return { key: 'before', label: `${o} 오픈`, detail: '' };
    if (bs && be && now.minutes >= toMin(bs) && now.minutes < toMin(be)) return { key: 'break', label: '점심시간', detail: `${be}부터` };
    if (now.minutes >= cm) {
      if (p.emergency) return { key: 'er', label: '응급실 24시', detail: '외래 진료 종료' };
      return { key: 'closed', label: closeLabel, detail: '' };
    }
    return { key: 'open', label: openLabel, detail: `${c}까지` };
  }

  function hoursSummary(p) {
    if (!p.hours) return '';
    const uniq = new Set();
    Object.values(p.hours).forEach((d) => uniq.add(d && d.length ? d[0] + '-' + d[1] : '휴무'));
    return uniq.size === 1 ? Array.from(uniq)[0] : '';
  }

  function isNight(p) {
    if (!p.hours) return false;
    if (p.cat === 'medical' || p.cat === 'pharmacy') {
      return DAY_ORDER.slice(0, 5).some((d) => p.hours[d] && p.hours[d].length && toMin(p.hours[d][1]) >= 20 * 60 + 30);
    }
    return closesLate(p);
  }
  function closesLate(p) {
    if (!p.hours) return false;
    return Object.values(p.hours).some((v) => {
      if (!v || v.length < 2) return false;
      const o = toMin(v[0]), c = toMin(v[1]);
      if (c <= o) return true;
      return c >= 23 * 60 + 30;
    });
  }
  function closeMinutesOf(p, now) {
    if (p.always) return 24 * 60;
    if (!p.hours) return null;
    const d = p.hours[now.day];
    if (!d || d.length < 2) return null;
    const o = toMin(d[0]), c = toMin(d[1]);
    return c <= o ? c + 24 * 60 : c;
  }

  /* ── distance ── */
  function haversine(a, b) {
    const R = 6371, rad = (x) => x * Math.PI / 180;
    const dLat = rad(b.lat - a.lat), dLon = rad(b.lng - a.lng);
    const s = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(s));
  }
  function distText(km) {
    if (km == null) return '';
    return km < 1 ? Math.round(km * 1000) + 'm' : km.toFixed(1) + 'km';
  }

  /* ── data load ── */
  const FILES = ['places', 'outing', 'deals', 'news', 'meta', 'bus', 'festivals', 'gas', 'ev', 'h2', 'benefits'];
  async function load() {
    const out = {};
    await Promise.all(FILES.map(async (k) => {
      const bust = k === 'places' ? '20261204-2' : String(Math.floor(Date.now() / 60000));
      const r = await fetch(`data/${k}.json?v=${bust}`, { cache: 'no-store' });
      if (!r.ok) throw new Error(`${k}.json ${r.status}`);
      out[k] = await r.json();
    }));
    DATA = out;
    DATA.places = out.places.items || [];
    DATA.outing = out.outing || { items: [] };
    DATA.outing.items = DATA.outing.items || [];
    DATA.festivals = out.festivals || { items: [] };
    DATA.festivals.items = DATA.festivals.items || [];
    window.__NAEPO_PLACE_COUNT = DATA.places.length;
    window.__NAEPO_READY = true;
  }

  /* ── routing ── */
  function applyHash() {
    const raw = (location.hash || '#/home').replace(/^#\/?/, '');
    const [tab, qs] = raw.split('?');
    const params = new URLSearchParams(qs || '');
    const nextTab = ['home', 'deals', 'life', 'news', 'bus', 'festivals', 'gas', 'benefits'].includes(tab) ? tab : 'home';
    if (nextTab !== state.tab) {
      state.q = '';
      state.region = 'all';
      state.cat = 'all';
      state.sort = 'pick';
      state.openOnly = false;
      state.favOnly = false;
      state.late = false;
      state.docdoc = false;
      state.infant = false;
      state.flu = false;
      state.medDept = 'all';
      state.newsFilter = 'all';
      state.province = 'all';
      state.busGroup = 'all';
      state.busQ = '';
      state.festRegion = 'all';
      state.festOngoing = false;
      state.benefitCat = 'all';
      state.gasProduct = 'gasoline';
      state.gasGu = 'all';
      state.gasLimit = 40;
      state.gasRadius = 0;
    }
    state.tab = nextTab;
    if (params.has('cat')) state.cat = params.get('cat');
    if (params.has('dept') && MED_DEPT[params.get('dept')]) state.medDept = params.get('dept');
    if (state.cat !== 'medical') { state.docdoc = false; state.infant = false; state.flu = false; state.medDept = 'all'; }
    if (params.has('filter')) state.newsFilter = params.get('filter');
    if (params.has('bcat')) state.benefitCat = params.get('bcat');
    if (params.has('province')) state.province = params.get('province');
    if (params.has('prod') && GAS_PRODUCT[params.get('prod')]) state.gasProduct = params.get('prod');
    if (params.has('gu')) state.gasGu = params.get('gu');
    state.openOnly = params.get('open') === '1';
    state.favOnly = params.get('fav') === '1';
    state.late = params.get('late') === '1';
    if (params.has('q')) state.q = params.get('q');
    else if (nextTab === 'life') state.q = '';
    resetLimit();
    render();
    window.scrollTo({ top: 0, behavior: 'auto' });
  }

  function go(tab, opts = {}) {
    const p = new URLSearchParams();
    if (opts.cat) p.set('cat', opts.cat);
    if (opts.open) p.set('open', '1');
    if (opts.fav) p.set('fav', '1');
    if (opts.late) p.set('late', '1');
    if (opts.province) p.set('province', opts.province);
    if (opts.filter) p.set('filter', opts.filter);
    if (opts.bcat) p.set('bcat', opts.bcat);
    if (opts.prod) p.set('prod', opts.prod);
    if (opts.gu) p.set('gu', opts.gu);
    const qs = p.toString();
    const next = `#/${tab}${qs ? '?' + qs : ''}`;
    if (location.hash === next) applyHash();
    else location.hash = next;
  }

  /* ── shared bits ── */
  function statusChip(p) {
    const s = statusOf(p);
    return `<span class="status ${s.key}"><i></i>${esc(s.label)}${s.detail ? ` <b style="font-weight:700">· ${esc(s.detail)}</b>` : ''}</span>`;
  }
  function topBadges(p) {
    const out = [];
    if (p.emergency) out.push('<span class="mini-tag er">응급실 24시</span>');
    if (p.free) out.push('<span class="mini-tag free">무료</span>');
    if (p.cat === 'medical' || p.cat === 'pharmacy') {
      if (isNight(p)) out.push('<span class="mini-tag night">야간진료</span>');
    } else if (EAT_CATS.includes(p.cat)) {
      if (!p.always && closesLate(p)) out.push('<span class="mini-tag night">심야</span>');
    }
    return out.join('');
  }
  function isOpenNow(p, now) {
    return ['open', 'always', 'er'].includes(statusOf(p, now || nowKST()).key);
  }
  function openCountByCat(now) {
    const n = now || nowKST();
    const out = { all: 0, food: 0, cafe: 0, bar: 0 };
    DATA.places.forEach((p) => {
      if (!isOpenNow(p, n)) return;
      out.all += 1;
      if (out[p.cat] != null) out[p.cat] += 1;
    });
    return out;
  }
  function telHref(phone) { return 'tel:' + String(phone).replace(/[^0-9+]/g, ''); }

  /* ── 길찾기 (카카오맵 · 네이버지도 · 티맵) ── */
  function isMobileDevice() {
    return /Android|iPhone|iPad|iPod|IEMobile|Opera Mini|Mobile/i.test(navigator.userAgent || '');
  }
  function isAndroidDevice() {
    return /Android/i.test(navigator.userAgent || '');
  }
  function naverBusAppHref(query, fallbackUrl) {
    if (isAndroidDevice()) {
      return `intent://search/bus?query=${encodeURIComponent(query)}&appname=${encodeURIComponent('https://naepo-pick.github.io')}#Intent;scheme=nmap;action=android.intent.action.VIEW;category=android.intent.category.BROWSABLE;package=com.nhn.android.nmap;S.browser_fallback_url=${encodeURIComponent(fallbackUrl)};end`;
    }
    return fallbackUrl;
  }
  function naviLinks(p) {
    const name = String(p.name || '').trim();
    const enc = encodeURIComponent(name);
    const lat = Number(p.lat), lng = Number(p.lng);
    const has = p.lat != null && p.lng != null && isFinite(lat) && isFinite(lng);
    const fallbackQ = encodeURIComponent([name, p.addr].filter(Boolean).join(' '));
    if (!has) {
      return {
        has: false,
        kakao: `https://map.kakao.com/?q=${fallbackQ}`,
        naver: `https://map.naver.com/p/search/${fallbackQ}`,
        tmap: ''
      };
    }
    return {
      has: true,
      // 카카오맵: 장소명,위도,경도 (PC·모바일 웹 → 카카오맵/카카오내비 앱 연결)
      kakao: `https://map.kakao.com/link/to/${enc},${lat},${lng}`,
      // 네이버지도: 모바일은 appLink.naver(500 lng 오류 방지), PC는 index.nhn 길찾기
      naver: isMobileDevice()
        ? `https://m.map.naver.com/appLink.naver?elng=${lng}&elat=${lat}&eText=${enc}&menu=route&routeType=1&pathType=0&appMenu=route&app=Y&appmarket=N`
        : `https://map.naver.com/index.nhn?elng=${lng}&elat=${lat}&etext=${enc}&menu=route&pathType=1`,
      // 티맵: 모바일 앱 딥링크 (goalx=경도, goaly=위도)
      tmap: `tmap://route?goalname=${enc}&goalx=${lng}&goaly=${lat}`
    };
  }
  function naviBlock(p) {
    const nav = naviLinks(p);
    const mobile = isMobileDevice();
    const tmap = nav.tmap
      ? (mobile
        ? `<a class="navi-btn navi-tmap" href="${esc(nav.tmap)}" data-action="tmap" data-name="${esc(p.name)}" title="티맵 앱으로 길찾기">${naviMark('T')}티맵</a>`
        : `<button class="navi-btn navi-tmap is-pc" type="button" data-action="tmap" data-name="${esc(p.name)}" title="티맵은 스마트폰 앱에서만 열립니다">${naviMark('T')}티맵<small>모바일 전용</small></button>`)
      : `<span class="navi-btn navi-tmap is-pc" aria-disabled="true">${naviMark('T')}티맵<small>좌표 없음</small></span>`;
    return `<div class="sheet-block sheet-navi">
        <h3>🚗 길찾기</h3>
        <div class="navi-grid">
          <a class="navi-btn navi-kakao" href="${esc(nav.kakao)}" target="_blank" rel="noopener">${naviMark('K')}카카오맵</a>
          <a class="navi-btn navi-naver" href="${esc(nav.naver)}" target="_blank" rel="noopener">${naviMark('N')}네이버지도</a>
          ${tmap}
        </div>
        <p class="navi-note">${nav.has
          ? (mobile
            ? '티맵은 앱이 설치돼 있어야 열려요. 앱이 없으면 카카오맵이나 네이버지도를 눌러 주세요.'
            : '티맵은 스마트폰 앱에서만 열립니다. PC에서는 카카오맵·네이버지도를 이용해 주세요.')
          : '좌표가 없어 장소명으로 검색합니다. 카카오맵·네이버지도에서 주소로 확인해 주세요.'}</p>
      </div>`;
  }
  function naviMark(ch) { return `<span class="navi-mark" aria-hidden="true">${ch}</span>`; }
  function highlight(text, q) {
    const safe = esc(text);
    if (!q || q.trim().length < 1) return safe;
    const needle = q.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    try { return safe.replace(new RegExp(needle, 'gi'), (m) => `<mark>${m}</mark>`); } catch (e) { return safe; }
  }
  function favBtn(p, big) {
    const on = favs.has(p.id);
    return `<button class="fav-btn" type="button" data-action="fav" data-id="${esc(p.id)}" aria-pressed="${on}" aria-label="${esc(p.name)} 즐겨찾기" title="즐겨찾기"${big ? ' style="width:40px;height:40px;border-radius:13px"' : ''}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.6l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.5 9.8l5.9-.9z"/></svg>
    </button>`;
  }
  function placeRegionLabel(p) {
    if (p.cat === 'outing') {
      const pr = PROVINCE[p.province] || p.region || '';
      const area = p.area && p.province !== 'chungnam' ? ' ' + p.area : '';
      return (pr + area).trim();
    }
    return REGION[p.region] || '';
  }

  // 카카오·네이버·구글 별점 (확인된 플랫폼만)
  const RATING_EMBLEM = {
    kakao: `<svg class="rt-ico" viewBox="0 0 16 16" aria-hidden="true"><rect width="16" height="16" rx="4" fill="#FEE500"/><path d="M8 3.6c-2.6 0-4.7 1.6-4.7 3.6 0 1.3.8 2.4 2.1 3l-.4 1.9c-.1.2.1.3.3.2l2.1-1.4h.6c2.6 0 4.7-1.6 4.7-3.6S10.6 3.6 8 3.6z" fill="#3C1E1E"/></svg>`,
    naver: `<svg class="rt-ico" viewBox="0 0 16 16" aria-hidden="true"><rect width="16" height="16" rx="4" fill="#03C75A"/><path d="M9.6 8.3L6.3 3.6H4v8.8h2.4V7.7l3.3 4.7H12V3.6H9.6z" fill="#fff"/></svg>`,
    google: `<svg class="rt-ico" viewBox="0 0 16 16" aria-hidden="true"><rect width="16" height="16" rx="4" fill="#fff" stroke="#E2E8F0" stroke-width="1"/><path d="M12.6 8.1c0-.3 0-.7-.1-1H8v1.9h2.6c-.1.6-.4 1.1-.9 1.4v1.2h1.5c.9-.8 1.4-2 1.4-3.5z" fill="#4285F4"/><path d="M8 12.8c1.3 0 2.4-.4 3.2-1.2l-1.5-1.2c-.4.3-1 .5-1.7.5-1.3 0-2.4-.9-2.8-2.1H3.6v1.2c.8 1.6 2.5 2.8 4.4 2.8z" fill="#34A853"/><path d="M5.2 8.8c-.1-.3-.2-.6-.2-.9s.1-.6.2-.9V5.8H3.6c-.3.6-.5 1.4-.5 2.1s.2 1.5.5 2.1l1.6-1.2z" fill="#FBBC05"/><path d="M8 5c.7 0 1.3.2 1.8.7l1.4-1.4C10.4 3.5 9.3 3.1 8 3.1 6.1 3.1 4.4 4.2 3.6 5.8l1.6 1.2C5.6 5.9 6.7 5 8 5z" fill="#EA4335"/></svg>`,
  };
  function ratingItems(p) {
    const items = [];
    if (p.rating != null) items.push({ k: 'kakao', label: '카카오', v: p.rating, c: p.ratingCount });
    if (p.naverRating != null) items.push({ k: 'naver', label: '네이버', v: p.naverRating, c: p.naverRatingCount });
    if (p.googleRating != null) items.push({ k: 'google', label: '구글', v: p.googleRating, c: p.googleRatingCount });
    return items;
  }
  function cntText(n) {
    return n != null && n !== '' ? Number(n).toLocaleString('ko-KR') : '';
  }
  function ratingsInline(p) {
    const items = ratingItems(p);
    if (!items.length) return '';
    const body = items.map((it) => `<span class="rt rt-${it.k}" title="${it.label} 별점 ${it.v}${it.c ? ' · 후기 ' + cntText(it.c) + '건' : ''}">${RATING_EMBLEM[it.k]}<b>${it.v}</b>${it.c ? `<i>(${cntText(it.c)})</i>` : ''}</span>`).join('<span class="rt-sep" aria-hidden="true">·</span>');
    return `<span class="ratings">${body}</span>`;
  }
  function ratingsSheet(p) {
    const items = ratingItems(p);
    if (!items.length) return '';
    const body = items.map((it) => `<span class="srt srt-${it.k}">${RATING_EMBLEM[it.k]}${it.label} <b>${it.v}</b>${it.c ? ` <span class="rating-src">후기 ${cntText(it.c)}</span>` : ''}</span>`).join('<span class="rt-sep" aria-hidden="true">·</span>');
    return `<span class="sheet-ratings">${body}</span>`;
  }

  function medBadges(p, big) {
    if (p.cat !== 'medical') return '';
    const out = [];
    if (p.ddocdoc) out.push(`<span class="ddoc-badge${big ? ' big' : ''}"><i aria-hidden="true"></i>똑닥 접수·예약</span>`);
    if (p.infantCheckup) out.push('<span class="mini-tag baby">영유아검진</span>');
    if (p.fluShot) out.push('<span class="mini-tag flu">독감접종</span>');
    return out.length ? `<div class="med-badges">${out.join('')}</div>` : '';
  }

  function placeCard(p, opts = {}) {
    const q = state.q;
    const d = state.geo && p.lat ? haversine(state.geo, p) : null;
    const tags = (p.tags || []).slice(0, 3).map((t) => `<span class="tag">#${esc(t)}</span>`).join('');
    const tel = p.phone ? `<a class="act" href="${esc(telHref(p.phone))}" data-action="tel" data-id="${esc(p.id)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 3.5h3l1.5 4-2 1.4a12 12 0 005.9 5.9l1.4-2 4 1.5v3a2 2 0 01-2.2 2A16.5 16.5 0 014.6 5.7a2 2 0 012-2.2z"/></svg>전화</a>` : '';
    const map = p.map ? `<a class="act" href="${esc(p.map)}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>지도</a>` : '';
    return `<article class="place-card" data-id="${esc(p.id)}">
      <div class="place-top">
        <span class="cat-badge">${CAT_EMOJI[p.cat] || '📍'} ${esc(CAT[p.cat] ? CAT[p.cat].label : '장소')} · ${esc(placeRegionLabel(p))}</span>
        ${favBtn(p)}
      </div>
      <button type="button" data-action="open-place" data-id="${esc(p.id)}" style="text-align:left;display:block;width:100%">
        <h3 class="place-name">${highlight(p.name, q)}</h3>
        ${medBadges(p)}
        <div class="status-row">${statusChip(p)}${topBadges(p)}${ratingsInline(p)}${d != null ? `<span class="dist">${distText(d)}</span>` : ''}</div>
        ${p.sub ? `<div class="place-sub">${highlight(p.sub, q)}</div>` : ''}
      </button>
      <div class="addr"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/></svg><span>${highlight(p.addr, q)}</span></div>
      ${tags ? `<div class="tags">${tags}</div>` : ''}
      <div class="place-actions">${p.ddocdocUrl ? `<a class="act ddoc-act" href="${esc(p.ddocdocUrl)}" target="_blank" rel="noopener">똑닥 바로가기</a>` : ''}${tel}${map}<button class="act" type="button" data-action="open-place" data-id="${esc(p.id)}">자세히</button></div>
    </article>`;
  }

  function placeSheet(p) {
    const today = nowKST().day;
    const rows = DAY_ORDER.map((d) => {
      const v = p.hours ? p.hours[d] : undefined;
      let txt = '확인 필요';
      if (v === undefined || v === null) txt = '확인 필요';
      else if (!v.length) txt = '휴무';
      else {
        const overnight = v[1] <= v[0];
        txt = `${v[0]} – ${v[1]}${overnight ? ' <span style="color:#8698AA">(다음 날)</span>' : ''}` + (v[2] ? ` <span style="color:#8698AA">(휴게 ${v[2]}–${v[3]})</span>` : '');
      }
      return `<tr class="${d === today ? 'today' : ''}"><th>${DAY_KR[d]}</th><td>${txt}</td></tr>`;
    }).join('');
    const tel = p.phone ? `<a class="cta" href="${esc(telHref(p.phone))}">전화 ${esc(p.phone)}</a>` : '';
    const map = p.map ? `<a class="cta line" href="${esc(p.map)}" target="_blank" rel="noopener">구글맵에서 보기</a>` : '';
    const on = favs.has(p.id);
    return `<div class="sheet-handle"></div>
      <div class="sheet-head">
        <div>
          <span class="sheet-cat">${CAT_EMOJI[p.cat] || '📍'} ${esc(CAT[p.cat] ? CAT[p.cat].label : '장소')} · ${esc(placeRegionLabel(p))}</span>
          <h2 id="sheetTitle">${esc(p.name)}</h2>
          <div class="sheet-sub">${esc(p.sub || '')}${ratingsSheet(p)}</div>
        </div>
        <button class="sheet-close" type="button" data-action="close-sheet" aria-label="닫기">✕</button>
      </div>
      <div class="sheet-status">${statusChip(p)}${topBadges(p)}</div>
      ${p.desc ? `<p class="sheet-desc">${esc(p.desc)}</p>` : ''}
      ${p.cat === 'medical' && (p.ddocdoc || p.infantCheckup || p.fluShot) ? `<div class="sheet-block sheet-med">
        <h3>진료 접수·검진</h3>
        ${medBadges(p, true)}
        ${p.ddocdocUrl ? `<a class="cta ddoc-cta" href="${esc(p.ddocdocUrl)}" target="_blank" rel="noopener">똑닥에서 접수·예약하기</a>` : ''}
        ${p.fluTags && p.fluTags.length ? `<p class="hours-note">독감 국가예방접종 대상: ${p.fluTags.map(esc).join(' · ')}</p>` : ''}
        <p class="hours-note">접수·예약 가능 여부는 2026-12-05 똑닥 병원 정보에서, 영유아검진·독감접종 지정 여부는 내포신도시·국민건강보험공단 공개 자료에서 확인했습니다. 실제 접수는 똑닥 앱에서 진행되고, 방문 전 병원에 한 번 더 확인하시면 좋습니다.</p>
      </div>` : ''}
      <div class="sheet-block">
        <h3>${p.cat === 'outing' ? '운영 시간' : '영업시간'}</h3>
        <table class="hours-table"><tbody>${rows}</tbody></table>
        ${p.hoursNote ? `<p class="hours-note">${esc(p.hoursNote)}</p>` : ''}
        ${p.hours ? '<p class="hours-note">카카오맵·구글맵 확인 기준 · 방문 전 전화 확인을 권합니다.</p>' : '<p class="hours-note">영업시간이 확인되지 않았어요. 전화로 확인하시면 헛걸음이 없습니다.</p>'}
        ${ratingItems(p).length ? '<p class="hours-note">별점·후기는 카카오맵·네이버 플레이스·구글맵에서 확인한 값입니다(2026-12-09 기준). 확인 시점에 따라 달라질 수 있어요.</p>' : ''}
      </div>
      <div class="sheet-map">
        <div><b>${esc(p.addr)}</b>${p.phone ? esc(p.phone) : (p.cat === 'outing' ? '전화번호는 시설 홈페이지 확인' : '전화번호 확인 필요')}</div>
      </div>
      ${naviBlock(p)}
      <div class="sheet-actions">
        ${tel}
        ${map}
        <button class="cta line" type="button" data-action="fav" data-id="${esc(p.id)}" aria-pressed="${on}">${on ? '★ 즐겨찾기 해제' : '☆ 즐겨찾기에 저장'}</button>
      </div>`;
  }

  function dealCard(it) {
    const isToday = it.date === DATA.deals.updated;
    const dc = DEAL_CAT[it.cat] || DEAL_CAT.all;
    return `<article class="deal-card" data-cat="${esc(it.cat || 'all')}" data-discount="${it.discount}" data-price="${it.price}">
      <div class="deal-thumb" aria-hidden="true">${it.emoji || '🛍️'}</div>
      <div class="deal-body">
        <div class="deal-badges">
          <span class="pill-pct">${it.discount}%</span>
          <span class="pill-cat">${dc.emoji} ${esc(dc.label)}</span>
          ${it.badge ? `<span class="pill-wow">${esc(it.badge)}</span>` : ''}
          ${isToday ? '' : `<span class="pill-date">${esc(it.date.slice(5).replace('-', '/'))}</span>`}
        </div>
        <h3>${esc(it.name)}</h3>
        <div class="deal-feats">${(it.features || []).slice(0, 3).map((f) => `<span>${esc(f)}</span>`).join('')}</div>
        <div class="deal-price-sm"><strong>${won(it.price)}</strong><s>${won(it.original)}</s></div>
        <a class="cta small" href="${esc(it.link)}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 최저가 보기 →</a>
      </div>
    </article>`;
  }

  const CY_KINDS = {
    cheongyak: { label: '청약 발표·계약', emoji: '📝' },
    lease: { label: '공공임대', emoji: '🏠' },
    upcoming: { label: '분양 예정', emoji: '🏗' }
  };
  const DEV_CATS = [
    { key: '교통', short: '교통', label: '교통', emoji: '🚄' },
    { key: '의료', short: '의료', label: '의료', emoji: '🏥' },
    { key: '교육·연구', short: '교육', label: '교육·연구', emoji: '🎓' },
    { key: '문화·체육', short: '문화', label: '문화·체육', emoji: '🎭' },
    { key: '산업·공공', short: '산업', label: '산업·공공', emoji: '🏭' }
  ];
  const DEV_CAT_MAP = DEV_CATS.reduce((m, c) => { m[c.key] = c; return m; }, {});
  function kstYear() {
    return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul', year: 'numeric' }).format(new Date()).slice(0, 4);
  }
  function kstToday() {
    return new Date(new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()) + 'T00:00:00+09:00').getTime();
  }
  function newsDaysFromToday(n) {
    const t = new Date(String(n.date) + 'T00:00:00+09:00').getTime();
    if (!isFinite(t)) return 999;
    return Math.round((t - kstToday()) / 86400000);
  }

  function newsCard(n) {
    const [yy, mm, dd] = String(n.date).split('-');
    const chipTop = n.chip && n.chip.top ? n.chip.top : (yy === kstYear() ? `${mm}월` : `${yy}.${mm}`);
    const chipMain = n.chip && n.chip.main ? n.chip.main : dd;
    const devCat = n.devCat ? DEV_CAT_MAP[n.devCat] : null;
    const devFacts = n.devCat ? `<div class="cy-facts dev-facts">
          <div><small>위치</small><b>${esc(n.region || '')}</b></div>
          <div><small>규모</small><b>${esc(n.scale || '')}</b></div>
          <div><small>일정</small><b class="cy-when">${esc(n.schedule || '')}</b></div>
        </div>` : '';
    const dev = n.dev
      ? `<span class="news-dev ${esc(n.dev)}">${n.dev === 'confirmed' ? '🏗 개발 확정' : '🕒 개발 예정·추진'}</span>`
      : '';
    const cyKind = n.kind ? (CY_KINDS[n.kind] || CY_KINDS.cheongyak) : null;
    const cyBadge = cyKind
      ? `<span class="news-dev cy ${esc(n.kind)}">${cyKind.emoji} ${esc(cyKind.label)}</span>`
      : '';
    const cyFacts = n.kind ? `<div class="cy-facts">
          <div><small>위치</small><b>${esc(n.region || '')}</b></div>
          <div><small>규모</small><b>${esc(n.scale || '')}</b></div>
          <div><small>일정</small><b class="cy-when">${esc(n.schedule || '')}</b></div>
        </div>` : '';
    const links = [
      n.link ? `<a class="news-link" href="${esc(n.link)}" target="_blank" rel="noopener">${esc(n.linkLabel || '자세히')} <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg></a>` : '',
      n.link2 ? `<a class="news-link" href="${esc(n.link2)}" target="_blank" rel="noopener">${esc(n.link2Label || '더 보기')} <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg></a>` : ''
    ].join('');
    const cls = n.dev ? ' dev' : (n.kind ? ' cy' : '');
    return `<article class="news-card${cls}">
      <div class="date-chip${n.kind ? ' cy' : ''}${devCat ? ' dev' : ''}">${devCat ? `<small>${esc(devCat.short)}</small><b class="dc-emoji">${devCat.emoji}</b>` : `<small>${esc(chipTop)}</small><b>${esc(chipMain)}</b>`}</div>
      <div class="news-body">
        <div class="news-meta">
          ${dev}${cyBadge}${n.dev || n.kind ? '' : `<span class="news-cat">${esc(n.cat)}</span>`}
          ${n.kind && n.region ? `<span class="news-region">📍 ${esc(n.region)}</span>` : ''}
          ${n.soon ? '<span class="news-hot soon">⏰ 임박</span>' : (n.hot ? '<span class="news-hot">이번 주</span>' : '')}
        </div>
        <h3>${esc(n.title)}</h3>
        <p>${esc(n.summary)}</p>
        ${cyFacts}${devFacts}
        <div class="news-foot"><span class="news-src">${esc(n.meta || '')}</span>${links}</div>
      </div>
    </article>`;
  }

  const NEWS_FILTERS = [
    { key: 'all', label: '전체', emoji: '✨' },
    { key: 'urban', label: '도시개발', emoji: '🏙' },
    { key: 'cheongyak', label: '청약·분양', emoji: '🏢' },
    { key: 'confirmed', label: '개발 확정', emoji: '✅' },
    { key: 'planned', label: '개발 예정·추진', emoji: '🕒' },
    { key: 'life', label: '생활·행사', emoji: '🎉' }
  ];
  function matchNewsFilter(n, key) {
    if (!key || key === 'all') return true;
    if (key === 'urban') return !!n.devCat;
    if (key === 'cheongyak') return !!n.kind || n.cat === '청약';
    if (key === 'dev') return !!n.dev;
    if (key === 'confirmed') return n.dev === 'confirmed';
    if (key === 'planned') return n.dev === 'planned';
    if (key === 'life') return !n.dev && !n.kind && n.cat !== '청약';
    return n.cat === key;
  }

  /* ── 전국 축제 ── */
  function festDay(iso) { return new Date(String(iso) + 'T00:00:00+09:00').getTime(); }
  function festState(f) {
    const t = kstToday();
    const s = festDay(f.start), e = festDay(f.end);
    if (!isFinite(s) || !isFinite(e)) return { key: 'unknown', label: '일정 확인', dday: '' };
    if (t < s) {
      const d = Math.round((s - t) / 86400000);
      return { key: 'upcoming', label: d === 1 ? '내일 시작' : '예정', dday: 'D-' + d };
    }
    if (t > e) return { key: 'ended', label: '종료', dday: '' };
    const d = Math.round((t - s) / 86400000);
    return { key: 'ongoing', label: d === 0 ? '오늘 시작' : '진행중', dday: d === 0 ? '' : 'D+' + d };
  }
  function festRange(f) {
    const a = String(f.start).split('-'), b = String(f.end).split('-');
    const md = (x) => `${Number(x[1])}.${Number(x[2])}`;
    if (f.start === f.end) return `${a[0]}.${md(a)}`;
    return `${a[0]}.${md(a)} ~ ${b[0] !== a[0] ? b[0] + '.' : ''}${md(b)}`;
  }
  function festMap(f) {
    const q = encodeURIComponent((f.mapQuery || f.addr || f.place || '').trim());
    return { kakao: `https://map.kakao.com/?q=${q}`, naver: `https://map.naver.com/p/search/${q}` };
  }
  function festOrder(f) {
    const k = festState(f).key;
    return k === 'ongoing' ? 0 : k === 'upcoming' ? 1 : k === 'ended' ? 2 : 3;
  }
  function festList() {
    let list = DATA.festivals.items.slice();
    if (state.festRegion !== 'all') list = list.filter((f) => FEST_GROUP[f.region] === state.festRegion);
    if (state.festOngoing) list = list.filter((f) => festState(f).key === 'ongoing');
    return list.sort((a, b) => (festOrder(a) - festOrder(b)) || String(a.start).localeCompare(String(b.start)));
  }
  function festCard(f) {
    const st = festState(f);
    const map = festMap(f);
    return `<article class="fest-card ${st.key}">
      <div class="fest-top">
        <span class="fest-state ${st.key}">${st.key === 'ongoing' ? '<i></i>' : ''}${esc(st.label)}</span>
        ${st.dday ? `<span class="fest-dday">${esc(st.dday)}</span>` : ''}
        <span class="fest-kind">${FEST_KIND[f.kind] || '🎪'} ${esc(f.kind || '축제')}</span>
        <span class="fest-area">📍 ${esc(f.area || '')}</span>
      </div>
      <h3>${esc(f.name)}</h3>
      <div class="fest-when"><b>${esc(festRange(f))}</b>${f.time ? `<span>· ${esc(f.time)}</span>` : ''}</div>
      <p class="fest-place">${esc(f.place)}</p>
      <p class="fest-desc">${esc(f.desc)}</p>
      <div class="fest-fee"><span aria-hidden="true">🎟</span>${esc(f.fee || '주최 공지 확인')}</div>
      <div class="fest-actions">
        <a class="cta small" href="${esc(f.link)}" target="_blank" rel="noopener">${esc(f.linkLabel || '자세히 보기')} <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg></a>
        <a class="fest-map kakao" href="${esc(map.kakao)}" target="_blank" rel="noopener">카카오맵</a>
        <a class="fest-map naver" href="${esc(map.naver)}" target="_blank" rel="noopener">네이버지도</a>
      </div>
    </article>`;
  }
  function festMini(f) {
    const st = festState(f);
    return `<button class="fest-mini" type="button" data-action="go" data-tab="festivals">
      <span class="fm-emoji" aria-hidden="true">${FEST_KIND[f.kind] || '🎪'}</span>
      <span class="fm-body"><strong>${esc(f.name)}</strong><small>${esc(festRange(f))} · ${esc(f.area || '')}</small></span>
      <span class="fm-dday ${st.key}">${esc(st.dday || st.label)}</span>
    </button>`;
  }
  function viewFestivals() {
    const all = DATA.festivals.items;
    const list = festList();
    const now = nowKST();
    const ongoing = all.filter((f) => festState(f).key === 'ongoing').length;
    const soon = all.filter((f) => {
      const st = festState(f);
      return st.key === 'upcoming' && Number(String(st.dday).replace('D-', '')) <= 14;
    }).length;
    const cnt = (k) => (k === 'all' ? all.length : all.filter((f) => FEST_GROUP[f.region] === k).length);
    return `
    <section class="section" style="margin-top:14px" aria-labelledby="festTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">FESTIVAL · 전국</span><h2 id="festTitle">🎉 전국 축제·행사</h2>
        <span class="sub">${esc(DATA.festivals.range || '2026년 12월 ~ 2027년 2월')} · ${all.length}건 · ${esc(DATA.festivals.updatedLabel || '')} 확인</span></div>
      </div>

      <div class="fest-sum">
        <button class="fest-sum-item ${state.festOngoing ? 'on' : ''}" type="button" data-action="toggle-fest-ongoing" aria-pressed="${state.festOngoing}">
          <span class="fs-emoji" aria-hidden="true">🟢</span><span class="fs-text"><b>${ongoing}곳</b><small>지금 진행 중 (눌러서 보기)</small></span>
        </button>
        <div class="fest-sum-item"><span class="fs-emoji" aria-hidden="true">⏰</span><span class="fs-text"><b>${soon}곳</b><small>2주 안에 시작</small></span></div>
      </div>

      <div class="chips" role="group" aria-label="축제 권역">
        ${FEST_REGIONS.map((r) => `<button class="chip" type="button" data-action="fest-region" data-region="${r.key}" aria-pressed="${state.festRegion === r.key}"><span class="c-emoji">${r.emoji}</span>${r.label} <b style="font-weight:850">${cnt(r.key)}</b></button>`).join('')}
      </div>
      <div class="filter-row">
        <button class="fchip" type="button" data-action="toggle-fest-ongoing" aria-pressed="${state.festOngoing}">🟢 지금 진행 중 <b style="font-weight:850">${ongoing}</b></button>
        <span class="fest-tip">진행 중인 곳을 먼저, 그다음 시작이 빠른 순서로 보여드려요.</span>
      </div>

      <div class="result-line" id="festLine"><span><b>${list.length}</b>건${state.festRegion !== 'all' ? ' · ' + FEST_REGIONS.find((r) => r.key === state.festRegion).label : ''}${state.festOngoing ? ' · 진행 중' : ''}</span><span>${now.clock} 기준</span></div>
      <div class="fest-grid">${list.map(festCard).join('') || '<p class="result-line">조건에 맞는 축제가 없어요. 다른 권역을 골라 보세요.</p>'}</div>

      <p class="disclosure" style="margin-top:18px"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>${esc(DATA.festivals.source || '')}</p>
    </section>`;
  }

  /* ── 주유소 최저가 (오피넷) ── */
  function askGeoForGas() {
    if (!navigator.geolocation) {
      state.gasRadius = 0;
      render();
      toast('이 브라우저에서는 위치를 쓸 수 없어요.');
      return;
    }
    toast('현재 위치를 확인하는 중…');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        state.geo = { lat: pos.coords.latitude, lng: pos.coords.longitude };
        state.geoAsked = true;
        render();
        toast('내 위치에서 가까운 곳부터 거리를 표시했어요');
      },
      (err) => {
        state.geoAsked = true;
        state.gasRadius = 0;
        render();
        const denied = err && err.code === 1;
        toast(denied
          ? '위치 권한이 꺼져 있어요. 브라우저 설정에서 위치를 허용하면 거리순으로 볼 수 있어요.'
          : '위치를 확인하지 못했어요. 잠시 후 다시 시도해 주세요.');
      },
      { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 }
    );
  }
  function gasDistText(km) {
    if (km == null || !isFinite(km)) return '';
    return km < 1 ? Math.round(km * 1000) + 'm' : km.toFixed(1) + 'km';
  }
  function gasDateText(x) {
    const d = (x.dates && x.dates[state.gasProduct]) || '';
    if (!d) return '신고일 확인';
    if (d === DATA.gas.updated) return '오늘 신고';
    const [, m, dd] = d.split('-');
    return `${Number(m)}/${Number(dd)} 신고`;
  }
  function gasMap(x) {
    const name = String(x.name || '').trim();
    const enc = encodeURIComponent(name);
    const q = encodeURIComponent([name, x.addr].filter(Boolean).join(' '));
    const lat = Number(x.lat), lng = Number(x.lng);
    if (!isFinite(lat) || !isFinite(lng)) {
      return { kakao: `https://map.kakao.com/?q=${q}`, naver: `https://map.naver.com/p/search/${q}` };
    }
    return {
      kakao: `https://map.kakao.com/link/to/${enc},${lat},${lng}`,
      naver: isMobileDevice()
        ? `https://m.map.naver.com/appLink.naver?elng=${lng}&elat=${lat}&eText=${enc}&menu=route&routeType=1&pathType=0&appMenu=route&app=Y&appmarket=N`
        : `https://map.naver.com/p/directions/-/${lng},${lat},${enc}/-/car`
    };
  }
  function gasCard(x, rank) {
    const price = x.prices[state.gasProduct];
    const map = gasMap(x);
    const medal = rank === 1 ? 'r1' : rank === 2 ? 'r2' : rank === 3 ? 'r3' : '';
    const cleanAddr = String(x.addr || '')
      .replace(/^충청남도\s*/, '').replace(/^충남\s*/, '').replace(/^충북\s*/, '').replace(/^내포신도시\s*/, '')
      .replace(new RegExp('^' + (x.gu || '\u0000') + '\\s*'), '');
    const dist = gasDistText(x.dist);
    return `<article class="gas-card ${medal}">
      <div class="gas-rank ${medal}" aria-label="${rank}위"><b>${rank}</b><small>위</small></div>
      <div class="gas-main">
        <div class="gas-top">
          <h3 class="gas-name">${esc(x.name)}</h3>
          <span class="brand-badge b-${esc(x.brandKey || 'etc')}">${esc(x.brand)}</span>
        </div>
        <div class="gas-price-row">
          <p class="gas-price"><b>${price.toLocaleString('ko-KR')}</b><span>원/L</span></p>
          <p class="gas-meta">${dist ? `<span class="gas-dist">📍 ${esc(dist)}</span>` : ''}${x.self ? '<span class="gas-self">셀프</span>' : ''}${x.lpgStation ? '<span class="gas-self lpg">LPG겸업</span>' : ''}<span class="gas-date">${esc(gasDateText(x))}</span></p>
        </div>
        <p class="gas-addr"><span class="ga-gu">${esc(x.gu || '내포')}</span>${esc(cleanAddr)}</p>
        <div class="gas-actions">
          <a class="gas-map naver" href="${esc(map.naver)}" target="_blank" rel="noopener">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.4"/></svg>네이버지도
          </a>
          <a class="gas-map kakao" href="${esc(map.kakao)}" target="_blank" rel="noopener">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.4"/></svg>카카오맵
          </a>
        </div>
      </div>
    </article>`;
  }
  function gasSegHtml() {
    const g = DATA.gas || {};
    const c = g.counts || {};
    const evc = (DATA.ev && DATA.ev.counts) || {};
    const h2 = DATA.h2 || {};
    const h2c = h2.counts || {};
    return GAS_PRODUCTS.map((p) => {
      const isEv = p.key === 'ev';
      const isH2 = p.key === 'h2';
      const lo = isEv ? null : isH2 ? (h2.lowest || null) : (g.lowest || {})[p.key];
      const low = isEv
        ? (evc.fast ? evc.fast.toLocaleString('ko-KR') + '<small>기</small>' : '—')
        : (lo ? lo.price.toLocaleString('ko-KR') + '<small>원</small>' : '—');
      const cnt = isEv ? (evc.total || 0).toLocaleString('ko-KR')
        : isH2 ? (h2c.total || 0).toLocaleString('ko-KR')
        : ((c.byProduct || {})[p.key] || 0);
      const cls = isEv ? ' ev' : isH2 ? ' h2' : '';
      return `<button class="gas-seg-btn${cls}" type="button" data-action="gas-prod" data-prod="${p.key}" aria-pressed="${state.gasProduct === p.key}">
          <span class="gs-top"><span class="gs-emoji" aria-hidden="true">${p.emoji}</span><span class="gs-label">${p.label}</span></span>
          <span class="gs-low">${low}</span>
          <span class="gs-cnt">${cnt}곳</span>
        </button>`;
    }).join('');
  }

  function evTypeLabel(code) {
    const t = ((DATA.ev && DATA.ev.types) || []).find((x) => x.code === code);
    return t ? t.label : '기타';
  }

  function evCard(x, rank) {
    const map = gasMap(x);
    const medal = rank === 1 ? 'r1' : rank === 2 ? 'r2' : rank === 3 ? 'r3' : '';
    const cleanAddr = String(x.addr || '')
      .replace(/^충청남도\s*/, '').replace(/^충남\s*/, '').replace(/^충북\s*/, '').replace(/^내포신도시\s*/, '')
      .replace(new RegExp('^' + (x.gu || '\u0000') + '\\s*'), '');
    const dist = gasDistText(x.dist);
    const chips = Object.keys(x.types || {}).sort()
      .map((code) => `<span class="ev-type${(DATA.ev.types || []).find((t) => t.code === code && t.speed === 'fast') ? ' fast' : ''}">${esc(evTypeLabel(code))} <b>${x.types[code]}</b></span>`)
      .join('');
    return `<article class="gas-card ev-card ${medal}">
      <div class="gas-rank ${medal}" aria-label="${rank}위"><b>${rank}</b><small>위</small></div>
      <div class="gas-main">
        <div class="gas-top">
          <h3 class="gas-name">${esc(x.name)}</h3>
          <span class="ev-badge">⚡ 전기차</span>
        </div>
        <div class="gas-price-row">
          <p class="ev-counts">
            ${x.fast ? `<span class="ev-f"><b>${x.fast}</b>급속</span>` : '<span class="ev-none">급속 없음</span>'}
            ${x.slow ? `<span class="ev-s"><b>${x.slow}</b>완속</span>` : ''}
            ${x.other ? `<span class="ev-o"><b>${x.other}</b>기타</span>` : ''}
          </p>
          <p class="gas-meta">${dist ? `<span class="gas-dist">📍 ${esc(dist)}</span>` : ''}<span class="gas-date">충전기 ${x.n}기</span></p>
        </div>
        <div class="ev-types">${chips}</div>
        <p class="gas-addr"><span class="ga-gu">${esc(x.gu || '내포')}</span>${esc(cleanAddr)}</p>
        <div class="gas-actions">
          <a class="gas-map naver" href="${esc(map.naver)}" target="_blank" rel="noopener">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.4"/></svg>네이버지도
          </a>
          <a class="gas-map kakao" href="${esc(map.kakao)}" target="_blank" rel="noopener">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.4"/></svg>카카오맵
          </a>
        </div>
      </div>
    </article>`;
  }

  function viewGasEv() {
    const e = DATA.ev;
    if (!e || !e.items || !e.items.length) {
      return `<div class="empty" style="margin-top:24px"><div class="e-emoji">⚡</div>
        <h3>전기차 충전소 정보를 불러오지 못했어요</h3><p>잠시 후 다시 열어 볼게요.</p></div>`;
    }
    const c = e.counts || {};
    const ge = state.geo;
    const base = e.items.map((x) => Object.assign({}, x, {
      dist: ge && x.lat != null && x.lng != null ? haversine(ge, { lat: x.lat, lng: x.lng }) : null
    }));
    const inRad = state.gasRadius ? base.filter((x) => x.dist != null && x.dist <= state.gasRadius) : base;
    const list = (state.gasGu === 'all' ? inRad.slice() : inRad.filter((x) => x.guKey === state.gasGu))
      .sort((a, b) => (b.fast - a.fast) || (b.n - a.n) || a.name.localeCompare(b.name, 'ko'));
    const shown = list.slice(0, state.gasLimit);
    const guCount = (k) => (k === 'all' ? inRad.length : inRad.filter((x) => x.guKey === k).length);
    const radCount = (r) => (!r ? base.length : base.filter((x) => x.dist != null && x.dist <= r).length);
    return `
    <section class="section gas-view" aria-labelledby="gasTitle">
      <div class="gas-head">
        <span class="eyebrow">EV · 카카오맵·환경공단</span>
        <h1 id="gasTitle">⚡ 내포 전기차 충전소</h1>
        <p class="gas-sub">${esc(e.updatedLabel || '')} 기준 · 충전소 <b>${(c.total || 0).toLocaleString('ko-KR')}</b>곳${c.chargers ? ` · 충전기 <b>${c.chargers.toLocaleString('ko-KR')}</b>기(급속 ${(c.fast || 0).toLocaleString('ko-KR')} · 완속 ${(c.slow || 0).toLocaleString('ko-KR')})` : ''}</p>
      </div>

      <div class="gas-seg" role="group" aria-label="충전 종류 선택">${gasSegHtml()}</div>

      <div class="chips gas-rad" role="group" aria-label="내 주변 거리">
        <span class="gas-rad-label">📍 내 주변</span>
        ${[0, 2, 5, 10].map((r) => `<button class="chip radar" type="button" data-action="gas-rad" data-rad="${r}" aria-pressed="${state.gasRadius === r}">${r === 0 ? '전체' : ` ${r}km`}<b>${r === 0 ? base.length : (state.geo ? radCount(r) : '')}</b></button>`).join('')}
        <span class="gas-rad-note">${state.gasRadius ? (state.geo ? '내 위치 기준' : '위치 확인 중') : ''}</span>
      </div>

      <div class="chips gas-gu" role="group" aria-label="구별 필터">
        <button class="chip" type="button" data-action="gas-gu" data-gu="all" aria-pressed="${state.gasGu === 'all'}">전체 <b>${guCount('all')}</b></button>
        ${(e.gus || []).map((r) => `<button class="chip" type="button" data-action="gas-gu" data-gu="${r.key}" aria-pressed="${state.gasGu === r.key}">${r.label} <b>${guCount(r.key)}</b></button>`).join('')}
      </div>

      <div class="result-line" id="gasLine">
        <span><b>${list.length.toLocaleString('ko-KR')}</b>곳 · 급속 많은 순${state.gasRadius ? ` · 내 주변 ${state.gasRadius}km` : ''}${state.gasGu !== 'all' ? ' · ' + ((e.gus || []).find((r) => r.key === state.gasGu) || {}).label : ''}</span>
        <span>${esc(e.updatedLabel || '')} 확인</span>
      </div>

      <div class="gas-list">
        ${shown.map((x, i) => evCard(x, i + 1)).join('') || `<p class="result-line">${state.gasRadius ? `내 주변 ${state.gasRadius}km 안에 충전소가 없어요. 반경을 넓혀 보세요.` : '조건에 맞는 충전소가 없어요. 다른 구를 골라 보세요.'}</p>`}
      </div>
      ${list.length > state.gasLimit ? `<div class="more-wrap"><button class="cta line" type="button" data-action="gas-more">더 보기 (${list.length - state.gasLimit}곳 남음)</button></div>` : ''}

      <div class="gas-tip">
        <h3>⚡ 확인해 두세요</h3>
        <ul>
          <li>충전소·충전기 정보는 <b>카카오맵에 등록된 환경부·한국환경공단 자료</b>를 ${esc(e.updatedLabel || '')}에 받은 값입니다.</li>
          <li>급속·완속은 충전기 타입 기준입니다. AC완속은 완속, DC콤보·DC차데모·NACS는 급속으로 나눴습니다.</li>
          <li>요금·실시간 빈자리·회원 전용 여부는 이 자료에 없어 표시하지 않았습니다. 방문 전 카카오맵이나 <b>무공해차 통합누리집(ev.or.kr)</b>에서 확인하세요.</li>
          <li>아파트·회사 충전기는 입주민·직원 전용일 수 있으니, 급한 충전은 급속 충전소를 먼저 보세요.</li>
          <li>거리 필터(2·5·10km)는 휴대폰 위치를 한 번 허용하면 내 주변 충전소만 골라 보여줍니다.</li>
        </ul>
        <p class="gas-src">${esc(e.source || '')} · 카카오맵(map.kakao.com)</p>
      </div>
    </section>`;
  }

  /* ── 💧 수소충전소 (수소유통정보시스템) ── */
  function h2Card(x, rank) {
    const map = gasMap(x);
    const medal = rank === 1 ? 'r1' : rank === 2 ? 'r2' : rank === 3 ? 'r3' : '';
    const cleanAddr = String(x.addr || '')
      .replace(/^충청남도\s*/, '').replace(/^충남\s*/, '').replace(/^충북\s*/, '').replace(/^내포신도시\s*/, '')
      .replace(new RegExp('^' + (x.gu || '\u0000') + '\\s*'), '');
    const dist = gasDistText(x.dist);
    const statusOff = x.status && x.status !== '영업중';
    const tel = String(x.phone || '').replace(/[^0-9+]/g, '');
    return `<article class="gas-card h2-card ${medal}">
      <div class="gas-rank ${medal}" aria-label="${rank}위"><b>${rank}</b><small>위</small></div>
      <div class="gas-main">
        <div class="gas-top">
          <h3 class="gas-name">${esc(x.name)}</h3>
          <span class="h2-badge ${esc(x.typeKey || 'solo')}">${esc(x.type || '수소')}</span>
        </div>
        <div class="gas-price-row">
          ${x.price
            ? `<p class="gas-price"><b>${x.price.toLocaleString('ko-KR')}</b><span>원/kg</span></p>`
            : '<p class="gas-price h2-noprice"><b>가격</b><span>확인 필요</span></p>'}
          <p class="gas-meta">${dist ? `<span class="gas-dist">📍 ${esc(dist)}</span>` : ''}${x.busPrice ? `<span class="gas-self lpg">버스·트럭 ${x.busPrice.toLocaleString('ko-KR')}원</span>` : ''}${statusOff ? `<span class="h2-status">${esc(x.status)}</span>` : ''}</p>
        </div>
        <div class="h2-facts">
          ${x.vehicles ? `<span class="h2-fact">🚗 ${esc(x.vehicles)}</span>` : ''}
          ${x.hoursText ? `<span class="h2-fact">🕒 ${esc(x.hoursText)}</span>` : ''}
          ${x.break ? `<span class="h2-fact brk">휴게 ${esc(x.break)}</span>` : ''}
          ${tel ? `<a class="h2-fact tel" href="tel:${esc(tel)}">📞 ${esc(x.phone)}</a>` : ''}
        </div>
        <p class="gas-addr"><span class="ga-gu">${esc(x.gu || '내포')}</span>${esc(cleanAddr)}${x.road ? ` <span class="h2-road">(${esc(x.road)})</span>` : ''}</p>
        ${x.note ? `<p class="h2-note">${esc(x.note)}</p>` : ''}
        <div class="gas-actions">
          <a class="gas-map naver" href="${esc(map.naver)}" target="_blank" rel="noopener">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.4"/></svg>네이버지도
          </a>
          <a class="gas-map kakao" href="${esc(map.kakao)}" target="_blank" rel="noopener">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-5.6 7-11a7 7 0 10-14 0c0 5.4 7 11 7 11z"/><circle cx="12" cy="10" r="2.4"/></svg>카카오맵
          </a>
        </div>
      </div>
    </article>`;
  }

  function viewGasH2() {
    const h = DATA.h2;
    if (!h || !h.items || !h.items.length) {
      return `<div class="empty" style="margin-top:24px"><div class="e-emoji">💧</div>
        <h3>수소충전소 정보를 불러오지 못했어요</h3><p>잠시 후 다시 열어 볼게요.</p></div>`;
    }
    const c = h.counts || {};
    const ge = state.geo;
    const base = h.items.map((x) => Object.assign({}, x, {
      dist: ge && x.lat != null && x.lng != null ? haversine(ge, { lat: x.lat, lng: x.lng }) : null
    }));
    const inRad = state.gasRadius ? base.filter((x) => x.dist != null && x.dist <= state.gasRadius) : base;
    const list = (state.gasGu === 'all' ? inRad.slice() : inRad.filter((x) => x.guKey === state.gasGu))
      .sort((a, b) => ((a.price == null) - (b.price == null)) || ((a.price || 0) - (b.price || 0)) || a.name.localeCompare(b.name, 'ko'));
    const shown = list.slice(0, state.gasLimit);
    const guCount = (k) => (k === 'all' ? inRad.length : inRad.filter((x) => x.guKey === k).length);
    const radCount = (r) => (!r ? base.length : base.filter((x) => x.dist != null && x.dist <= r).length);
    const lo = h.lowest;
    return `
    <section class="section gas-view" aria-labelledby="gasTitle">
      <div class="gas-head">
        <span class="eyebrow">H2 · 수소유통정보시스템</span>
        <h1 id="gasTitle">💧 내포 수소충전소</h1>
        <p class="gas-sub">${esc(h.updatedLabel || '')} 기준 · 수소충전소 <b>${(c.total || 0).toLocaleString('ko-KR')}</b>곳${lo ? ` · 최저 <b>${lo.price.toLocaleString('ko-KR')}</b>원/kg` : ''} · 가격 낮은 순</p>
      </div>

      <div class="gas-seg" role="group" aria-label="연료 선택">${gasSegHtml()}</div>

      <div class="chips gas-rad" role="group" aria-label="내 주변 거리">
        <span class="gas-rad-label">📍 내 주변</span>
        ${[0, 2, 5, 10].map((r) => `<button class="chip radar" type="button" data-action="gas-rad" data-rad="${r}" aria-pressed="${state.gasRadius === r}">${r === 0 ? '전체' : ` ${r}km`}<b>${r === 0 ? base.length : (state.geo ? radCount(r) : '')}</b></button>`).join('')}
        <span class="gas-rad-note">${state.gasRadius ? (state.geo ? '내 위치 기준' : '위치 확인 중') : ''}</span>
      </div>

      <div class="chips gas-gu" role="group" aria-label="구별 필터">
        <button class="chip" type="button" data-action="gas-gu" data-gu="all" aria-pressed="${state.gasGu === 'all'}">전체 <b>${guCount('all')}</b></button>
        ${(h.gus || []).map((r) => `<button class="chip" type="button" data-action="gas-gu" data-gu="${r.key}" aria-pressed="${state.gasGu === r.key}">${r.label} <b>${guCount(r.key)}</b></button>`).join('')}
      </div>

      <div class="result-line" id="gasLine">
        <span><b>${list.length}</b>곳 · 수소 가격 낮은 순${state.gasRadius ? ` · 내 주변 ${state.gasRadius}km` : ''}${state.gasGu !== 'all' ? ' · ' + ((h.gus || []).find((r) => r.key === state.gasGu) || {}).label : ''}</span>
        <span>${esc(h.updatedLabel || '')} 확인</span>
      </div>

      <div class="gas-list">
        ${shown.map((x, i) => h2Card(x, i + 1)).join('') || `<p class="result-line">${state.gasRadius ? `내 주변 ${state.gasRadius}km 안에 수소충전소가 없어요. 반경을 넓혀 보세요.` : '조건에 맞는 수소충전소가 없어요. 다른 구를 골라 보세요.'}</p>`}
      </div>
      ${list.length > state.gasLimit ? `<div class="more-wrap"><button class="cta line" type="button" data-action="gas-more">더 보기 (${list.length - state.gasLimit}곳 남음)</button></div>` : ''}

      <div class="gas-tip">
        <h3>💧 수소 충전 전에 확인하세요</h3>
        <ul>
          <li>가격은 <b>원/kg</b>이고, <b>승용(넥쏘 등) 기준</b>입니다. 버스·트럭 요금이 따로인 곳은 가격 옆에 함께 적었습니다.</li>
          <li>현재 내포신도시에 등록된 수소충전소는 <b>${(c.total || 0)}곳</b>이고, 가격이 확인된 곳을 낮은 순으로 보여드립니다.</li>
          <li>운영시간·운영 상태는 각 충전소가 수소유통정보시스템에 등록한 값입니다. <b>T/T교체</b>는 충전기(디스펜서) 교체 작업으로 일시 이용이 제한될 수 있다는 표시입니다.</li>
          <li>거리 필터(2·5·10km)는 휴대폰 위치를 한 번 허용하면 내 주변 충전소만 골라 보여줍니다.</li>
        </ul>
        <p class="gas-src">${esc(h.source || '')} · 수소유통정보시스템(h2nbiz.or.kr)</p>
      </div>
    </section>`;
  }

  function viewGas() {
    if (state.gasProduct === 'ev') return viewGasEv();
    if (state.gasProduct === 'h2') return viewGasH2();
    const g = DATA.gas;
    if (!g || !g.items || !g.items.length) {
      return `<div class="empty" style="margin-top:24px"><div class="e-emoji">⛽</div>
        <h3>주유소 가격을 불러오지 못했어요</h3><p>오피넷 공시 자료를 다시 확인해 볼게요.</p></div>`;
    }
    const prod = GAS_PRODUCT[state.gasProduct];
    const ge = state.geo;
    const base = g.items.filter((x) => x.prices && x.prices[state.gasProduct])
      .map((x) => (ge && x.lat != null && x.lng != null ? Object.assign({}, x, { dist: haversine(ge, { lat: x.lat, lng: x.lng }) }) : Object.assign({}, x, { dist: null })));
    const inRad = state.gasRadius ? base.filter((x) => x.dist != null && x.dist <= state.gasRadius) : base;
    const list = (state.gasGu === 'all' ? inRad.slice() : inRad.filter((x) => x.guKey === state.gasGu))
      .sort((a, b) => (a.prices[state.gasProduct] - b.prices[state.gasProduct]) || a.name.localeCompare(b.name, 'ko'));
    const shown = list.slice(0, state.gasLimit);
    const c = g.counts || {};
    const guCount = (k) => (k === 'all' ? inRad.length : inRad.filter((x) => x.guKey === k).length);
    const radCount = (r) => (!r ? base.length : base.filter((x) => x.dist != null && x.dist <= r).length);
    return `
    <section class="section gas-view" aria-labelledby="gasTitle">
      <div class="gas-head">
        <span class="eyebrow">GAS · 오피넷 공시</span>
        <h1 id="gasTitle">⛽ 내포 최저가 주유소</h1>
        <p class="gas-sub">${esc(g.updatedLabel || '')} 기준 · 주유소 <b>${c.station || 0}</b>곳 · LPG 충전소 <b>${c.lpg || 0}</b>곳 · 가격 낮은 순</p>
      </div>

      <div class="gas-seg" role="group" aria-label="유종 선택">${gasSegHtml()}</div>

      <div class="chips gas-rad" role="group" aria-label="내 주변 거리">
        <span class="gas-rad-label">📍 내 주변</span>
        ${[0, 2, 5, 10].map((r) => `<button class="chip radar" type="button" data-action="gas-rad" data-rad="${r}" aria-pressed="${state.gasRadius === r}">${r === 0 ? '전체' : ` ${r}km`}<b>${r === 0 ? base.length : (state.geo ? radCount(r) : '')}</b></button>`).join('')}
        <span class="gas-rad-note">${state.gasRadius ? (state.geo ? '내 위치 기준' : '위치 확인 중') : ''}</span>
      </div>

      <div class="chips gas-gu" role="group" aria-label="구별 필터">
        <button class="chip" type="button" data-action="gas-gu" data-gu="all" aria-pressed="${state.gasGu === 'all'}">전체 <b>${guCount('all')}</b></button>
        ${(g.gus || []).map((r) => `<button class="chip" type="button" data-action="gas-gu" data-gu="${r.key}" aria-pressed="${state.gasGu === r.key}">${r.label} <b>${guCount(r.key)}</b></button>`).join('')}
      </div>

      <div class="result-line" id="gasLine">
        <span><b>${list.length}</b>곳 · ${prod.label} 가격 낮은 순${state.gasRadius ? ` · 내 주변 ${state.gasRadius}km` : ''}${state.gasGu !== 'all' ? ' · ' + ((g.gus || []).find((r) => r.key === state.gasGu) || {}).label : ''}</span>
        <span>${esc(g.updatedLabel || '')} 공시</span>
      </div>

      <div class="gas-list">
        ${shown.map((x, i) => gasCard(x, i + 1)).join('') || `<p class="result-line">${state.gasRadius ? `내 주변 ${state.gasRadius}km 안에 이 유종을 파는 곳이 없어요. 반경을 넓혀 보세요.` : '이 유종을 파는 곳이 없어요. 다른 유종을 골라 보세요.'}</p>`}
      </div>
      ${list.length > state.gasLimit ? `<div class="more-wrap"><button class="cta line" type="button" data-action="gas-more">더 보기 (${list.length - state.gasLimit}곳 남음)</button></div>` : ''}

      <div class="gas-tip">
        <h3>⛽ 확인해 두세요</h3>
        <ul>
          <li>가격은 <b>한국석유공사 오피넷</b>에 각 주유소가 마지막으로 신고한 값이고, 신고일을 카드에 적었습니다.</li>
          <li>고급휘발유는 파는 곳만, LPG는 충전소(겸업 주유소 포함)만 나옵니다.</li>
          <li>셀프 주유소는 직접 넣는 만큼 더 싼 경우가 많습니다.</li>
          <li>거리 필터(2·5·10km)는 휴대폰 위치를 한 번 허용하면 내 주변 주유소만 골라 보여드립니다.</li>
        </ul>
        <p class="gas-src">${esc(g.source || '')} · 오피넷(www.opinet.co.kr)</p>
      </div>
    </section>`;
  }

  /* ── views ── */
  function placeRatingStats(p) {
    const vals = [p.rating, p.naverRating, p.googleRating].filter((v) => typeof v === 'number' && v > 0);
    const avg = vals.length ? vals.reduce((s, v) => s + v, 0) / vals.length : 0;
    const cnt = (p.ratingCount || 0) + (p.naverRatingCount || 0) + (p.googleRatingCount || 0);
    return { avg, cnt, has: vals.length > 0 };
  }

  function compareByRating(a, b) {
    const ra = placeRatingStats(a), rb = placeRatingStats(b);
    if (ra.has !== rb.has) return rb.has ? 1 : -1;
    if (ra.has && rb.has) {
      const qa = ra.cnt >= 5 ? 1 : 0, qb = rb.cnt >= 5 ? 1 : 0;
      if (qa !== qb) return qb - qa;
      if (Math.abs(rb.avg - ra.avg) >= 0.05) return rb.avg - ra.avg;
      if (rb.cnt !== ra.cnt) return rb.cnt - ra.cnt;
    }
    return (b.pick ? 1 : 0) - (a.pick ? 1 : 0) || a.name.localeCompare(b.name, 'ko');
  }

  function viewHome() {
    const now = nowKST();
    const counts = openCountByCat(now);
    const openCount = counts.all;
    const todays = DATA.deals.items.filter((d) => d.date === DATA.deals.updated);
    const top = todays.slice().sort((a, b) => b.discount - a.discount)[0];
    const openPlaces = DATA.places
      .filter((p) => isOpenNow(p, now))
      .sort((a, b) => {
        const ae = EAT_CATS.includes(a.cat) ? 1 : 0, be = EAT_CATS.includes(b.cat) ? 1 : 0;
        if (ae !== be) return be - ae;
        return compareByRating(a, b);
      })
      .slice(0, 8);
    const lateNight = DATA.places.filter((p) => EAT_CATS.includes(p.cat) && isOpenNow(p, now) && (p.always || (closeMinutesOf(p, now) || 0) > 24 * 60)).length;
    const weekendPicks = DATA.outing.items.filter((p) => p.province === 'chungnam').slice(0, 4);
    const festItems = DATA.festivals.items;
    const festOngoing = festItems.filter((f) => festState(f).key === 'ongoing').length;
    const festPicks = festItems.slice()
      .sort((a, b) => (festOrder(a) - festOrder(b)) || String(a.start).localeCompare(String(b.start)))
      .slice(0, 4);
    const newsRanked = DATA.news.items.slice().sort((a, b) => {
      const da = newsDaysFromToday(a), db = newsDaysFromToday(b);
      const ka = da >= 0 ? da : 100 + Math.abs(da);
      const kb = db >= 0 ? db : 100 + Math.abs(db);
      return ka - kb;
    });
    const news = newsRanked.slice(0, 3);
    const devCount = DATA.news.items.filter((n) => n.dev).length;
    const devConfirmed = DATA.news.items.filter((n) => n.dev === 'confirmed').length;
    const urbanCount = DATA.news.items.filter((n) => n.devCat).length;
    const cyCount = DATA.news.items.filter((n) => !!n.kind).length;
    const cySoon = DATA.news.items.filter((n) => n.kind && newsDaysFromToday(n) >= 0 && newsDaysFromToday(n) <= 7).length;
    const lifeCount = DATA.news.items.filter((n) => !n.dev && !n.kind).length;

    return `
    <section class="hero" aria-labelledby="heroTitle">
      <div class="hero-media">
        <picture>
          <source media="(max-width: 640px)" srcset="assets/hero-mobile.jpg?v=20261207-lib2" type="image/jpeg">
          <source srcset="assets/hero.jpg?v=20261207-lib2" type="image/jpeg">
          <img src="assets/hero.jpg?v=20261207-lib2" alt="내포픽 홈 배너 — 따뜻한 낮의 충남도서관 일러스트" fetchpriority="high" width="1600" height="900">
        </picture>
      </div>
      <div class="hero-inner">
        <span class="kicker"><i></i>충남 내포 · 생활정보 + 특가</span>
        <h1 id="heroTitle">내포 생활의<br>모든 순간을<br><span class="accent">한눈에.</span></h1>
        <p>식당·카페·술집부터 병원·약국, 마트, 아이랑 갈 곳과 버스 시간까지. 새벽 두 시에 앱을 열어도 지금 문 연 가게가 바로 보입니다.</p>
        <div class="hero-cta">
          <a class="cta hot" href="#/life?open=1">🔥 지금 문 연 가게 보기
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6"/></svg>
          </a>
          <a class="cta ghost gas" href="#/gas">⛽ 주유소·충전소</a>
          <a class="cta ghost" href="#/benefits">🏷️ 할인·이벤트</a>
          <a class="cta ghost" href="#/life?cat=medical">🏥 병원·약국 찾기</a>
        </div>
        <span class="hero-date">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>
          ${now.dateText} · 지금 ${now.clock}
        </span>
      </div>
    </section>

    <div class="live-strip">
      <a class="live-stat" href="#/news?filter=cheongyak" aria-label="청약·분양 일정 보기" style="text-decoration:none;color:inherit">
        <span class="ico" aria-hidden="true">🏢</span>
        <span class="live-text"><span class="num">${cyCount}<small>건</small></span><span class="lbl">청약·분양</span></span>
      </a>
      <button class="live-stat" type="button" data-action="go" data-tab="festivals">
        <span class="ico" aria-hidden="true">🎉</span>
        <span class="live-text"><span class="num">${DATA.festivals.items.length}<small>건</small></span><span class="lbl">전국 축제</span></span>
      </button>
      <button class="live-stat" type="button" data-action="go" data-tab="news">
        <span class="ico" aria-hidden="true">📌</span>
        <span class="live-text"><span class="num">${DATA.news.items.length}<small>건</small></span><span class="lbl">내포 소식</span></span>
      </button>
      <button class="live-stat" type="button" data-action="go" data-tab="bus">
        <span class="ico" aria-hidden="true">🚌</span>
        <span class="live-text"><span class="num">${DATA.bus.items.length}<small>개</small></span><span class="lbl">버스 노선</span></span>
      </button>
    </div>

    <div class="open-cats" role="group" aria-label="지금 문 연 곳 카테고리">
      <button type="button" data-action="go" data-tab="life" data-open="1" data-cat="food"><span>🍚</span>식당·맛집 <b>${counts.food}</b></button>
      <button type="button" data-action="go" data-tab="life" data-open="1" data-cat="cafe"><span>☕</span>카페 <b>${counts.cafe}</b></button>
      <button type="button" data-action="go" data-tab="life" data-open="1" data-cat="bar"><span>🍻</span>술집·야식 <b>${counts.bar}</b></button>
      ${lateNight ? `<button type="button" class="late" data-action="go" data-tab="life" data-open="1" data-late="1"><span>🌙</span>새벽까지 여는 곳 <b>${lateNight}</b></button>` : ''}
    </div>

    <section class="section" aria-labelledby="quickTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">QUICK</span><h2 id="quickTitle">무엇을 찾으세요?</h2></div>
      </div>
      <div class="quick-grid">
        <button class="quick eat" type="button" data-action="go" data-tab="life" data-cat="food"><span class="qi">🍚</span><strong>식당·맛집</strong><small>한식·고기·국밥</small></button>
        <button class="quick eat" type="button" data-action="go" data-tab="life" data-cat="cafe"><span class="qi">☕</span><strong>카페</strong><small>디저트·브런치</small></button>
        <button class="quick eat" type="button" data-action="go" data-tab="life" data-cat="bar"><span class="qi">🍻</span><strong>술집·야식</strong><small>포차·이자카야</small></button>
        <button class="quick" type="button" data-action="go" data-tab="life" data-cat="medical"><span class="qi">🏥</span><strong>병원·약국</strong><small>야간·주말 진료</small></button>
        <button class="quick" type="button" data-action="go" data-tab="life" data-cat="mart"><span class="qi">🛒</span><strong>마트·시장</strong><small>장보기</small></button>
        <button class="quick" type="button" data-action="go" data-tab="life" data-cat="outing"><span class="qi">🎡</span><strong>아이랑·나들이</strong><small>내포·전국 명소</small></button>
        <button class="quick" type="button" data-action="go" data-tab="bus"><span class="qi">🚌</span><strong>버스정보</strong><small>첫차·막차·실시간</small></button>
        <button class="quick" type="button" data-action="go" data-tab="deals"><span class="qi">🏷️</span><strong>오늘의 특가</strong><small>쿠팡 최저가</small></button>
        <button class="quick" type="button" data-action="go" data-tab="news"><span class="qi">📣</span><strong>소식·혜택</strong><small>공연·내포페이</small></button>
      </div>
    </section>

    <section class="section" aria-labelledby="openTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">OPEN NOW</span><h2 id="openTitle">🟢 지금 문 연 가게</h2><span class="sub">${now.dateText} ${now.clock} 기준 · 식당·카페·술집부터 야간 약국까지</span></div>
        <a class="more" href="#/life?open=1">전체 ${openCount}곳 <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a>
      </div>
      <div class="scroller">${openPlaces.map((p) => placeCard(p)).join('') || '<p class="result-line">지금은 문을 연 곳이 없어요. 영업시간을 확인해 보세요.</p>'}</div>
    </section>

    <section class="section" aria-labelledby="gasHomeTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">GAS · EV · H2</span><h2 id="gasHomeTitle">⛽ 오늘의 내포 최저가 + ⚡·💧 충전소</h2><span class="sub">${esc((DATA.gas && DATA.gas.updatedLabel) || '')} 공시 · 휘발유·경유·고급휘발유·LPG · 전기차 ${((DATA.ev && DATA.ev.counts && DATA.ev.counts.total) || 0).toLocaleString('ko-KR')}곳 · 수소 ${((DATA.h2 && DATA.h2.counts && DATA.h2.counts.total) || 0)}곳</span></div>
        <a class="more" href="#/gas">주유소 ${(DATA.gas && DATA.gas.counts && DATA.gas.counts.total) || 0} · 충전소 ${((DATA.ev && DATA.ev.counts && DATA.ev.counts.total) || 0).toLocaleString('ko-KR')} · 수소 ${((DATA.h2 && DATA.h2.counts && DATA.h2.counts.total) || 0)} <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a>
      </div>
      <div class="gas-home-grid">
        ${GAS_PRODUCTS.filter((p) => p.key !== 'ev' && p.key !== 'h2').map((p) => {
          const lo = DATA.gas && DATA.gas.lowest && DATA.gas.lowest[p.key];
          return `<a class="gas-home-tile" href="#/gas?prod=${p.key}">
            <span class="ght-label">${p.emoji} ${p.label}</span>
            <span class="ght-price">${lo ? lo.price.toLocaleString('ko-KR') + '<small>원</small>' : '—'}</span>
            <span class="ght-name">${esc(lo ? lo.name : '가격 정보 없음')}</span>
          </a>`;
        }).join('')}
        ${(() => {
          const evc = (DATA.ev && DATA.ev.counts) || {};
          return `<a class="gas-home-tile ev" href="#/gas?prod=ev">
            <span class="ght-label">⚡ 전기차 충전소</span>
            <span class="ght-price">${(evc.total || 0).toLocaleString('ko-KR')}<small>곳</small></span>
            <span class="ght-name">${(evc.fast || evc.slow) ? `급속 ${(evc.fast || 0).toLocaleString('ko-KR')}기 · 완속 ${(evc.slow || 0).toLocaleString('ko-KR')}기` : '카카오맵 등록 충전소'}</span>
          </a>`;
        })()}
        ${(() => {
          const h2 = DATA.h2 || {};
          const h2c = h2.counts || {};
          return `<a class="gas-home-tile h2" href="#/gas?prod=h2">
            <span class="ght-label">💧 수소충전소</span>
            <span class="ght-price">${(h2c.total || 0)}<small>곳</small></span>
            <span class="ght-name">${h2.lowest ? '최저 ' + h2.lowest.price.toLocaleString('ko-KR') + '원/kg · ' + esc(h2.lowest.name) : '가격 정보 없음'}</span>
          </a>`;
        })()}
      </div>
    </section>

    <section class="section" aria-labelledby="dealTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">TODAY'S DEAL</span><h2 id="dealTitle">🔥 오늘의 쿠팡 특가</h2><span class="sub">${esc(DATA.deals.updatedLabel || '12월 2일')} 확인 · 최대 ${Math.max(...todays.map((d) => d.discount))}% 할인</span></div>
        <a class="more" href="#/deals">전체 ${DATA.deals.items.length}건 <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a>
      </div>
      <div class="deal-grid">${todays.slice().sort((a, b) => b.discount - a.discount).slice(0, 4).map(dealCard).join('')}</div>
      <p class="disclosure"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>${esc(DATA.deals.disclosure)}</p>
    </section>

    <section class="section" aria-labelledby="newsTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">NAEPO NEWS</span><h2 id="newsTitle">이번 주 내포 소식</h2><span class="sub">개발 확정·예정 ${devCount}건, 청약·분양 ${cyCount}건, 공연·혜택을 골랐어요</span></div>
        <a class="more" href="#/news">전체 보기 <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a>
      </div>
      <div class="news-grid">${news.map(newsCard).join('')}</div>
      <a class="cy-jump" href="#/news?filter=cheongyak">
        <span class="cj-ico" aria-hidden="true">🏢</span>
        <span class="cj-copy"><strong>청약·분양 모아보기</strong><small>${cySoon ? `당첨 발표·계약 임박 ${cySoon}건 · ` : ''}청약홈·LH 공고 ${cyCount}건</small></span>
        <span class="cj-go" aria-hidden="true">→</span>
      </a>
      <div class="home-news-filter">
        <button class="fchip" type="button" data-action="go" data-tab="news" data-filter="cheongyak">🏢 청약·분양 <b style="font-weight:850">${cyCount}</b></button>
        <button class="fchip" type="button" data-action="go" data-tab="news" data-filter="confirmed">🏗 개발 확정 <b style="font-weight:850">${devConfirmed}</b></button>
        <button class="fchip" type="button" data-action="go" data-tab="news" data-filter="urban">🏙 도시개발 <b style="font-weight:850">${urbanCount}</b></button>
        <button class="fchip" type="button" data-action="go" data-tab="news" data-filter="life">🎉 생활·행사 <b style="font-weight:850">${lifeCount}</b></button>
      </div>
    </section>

    <section class="section" aria-labelledby="festHomeTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">FESTIVAL · 전국</span><h2 id="festHomeTitle">🎉 이달의 전국 축제</h2><span class="sub">지금 진행 중 ${festOngoing}곳 · 12월~2월 ${DATA.festivals.items.length}건</span></div>
        <a class="more" href="#/festivals">전체 보기 <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a>
      </div>
      <div class="fest-mini-grid">${festPicks.map(festMini).join('')}</div>
    </section>

    <section class="section" aria-labelledby="pickTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">WITH KIDS</span><h2 id="pickTitle">주말에 아이랑</h2><span class="sub">내포 근교부터 전국 명소까지</span></div>
        <a class="more" href="#/life?cat=outing">아이랑·나들이 <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></a>
      </div>
      <div class="places-grid">${weekendPicks.map((p) => placeCard(p)).join('')}</div>
    </section>
    `;
  }

  function haystack(p) {
    return [p.name, p.sub, p.addr, p.desc, (p.tags || []).join(' '), CAT[p.cat] && CAT[p.cat].label,
      REGION[p.region], PROVINCE[p.province], p.area].join(' ').toLowerCase();
  }
  const SYN = {
    '삼겹살': ['고기', '구이', '돼지'], '고기': ['삼겹살', '갈비', '구이'], '갈비': ['고기'],
    '해장': ['국밥', '순대', '콩나물', '해장국'], '해장국': ['해장', '국밥', '순대', '콩나물', '감자탕'],
    '국밥': ['해장', '순대'], '야식': ['치킨', '족발', '분식', '곱창', '닭발', '야식'],
    '포차': ['주점', '안주', '호프', '야식'], '술집': ['주점', '호프', '이자카야', '펍', '꼬치'],
    '이자카야': ['주점', '꼬치', '펍'], '호프': ['맥주', '펍', '주점'], '치킨': ['야식'],
    '카페': ['커피', '디저트'], '커피': ['카페'], '회식': ['고기', '한식', '회식'],
    '버스': ['노선', '급행', '콜버스'], '놀이터': ['공원', '나들이'], '동물원': ['나들이', '아이랑'],
    '아이스크림·빙수': ['아이스크림', '젤라또', '빙수', '요거트', '설빙', '아이스'],
    '아이스크림': ['젤라또', '빙수', '요거트', '아이스'], '젤라또': ['아이스크림', '빙수'],
    '빙수': ['아이스크림', '젤라또', '설빙'], '빵집': ['베이커리', '제과', '빵', '파리바게뜨', '뚜레쥬르'],
    '베이커리': ['빵집', '제과', '빵'], '빵': ['빵집', '베이커리', '제과'], '케이크': ['빵집', '디저트'],
    '도넛': ['빵집', '던킨', '크리스피크림']
  };

  function filteredPlaces() {
    const q = state.q.trim().toLowerCase();
    const isOuting = state.cat === 'outing';
    const pool = isOuting ? DATA.outing.items : DATA.places;
    let list = pool.filter((p) => {
      if (isOuting) {
        if (state.province !== 'all' && p.province !== state.province) return false;
        return true;
      }
      if (state.region !== 'all' && p.region !== state.region) return false;
      if (state.cat !== 'all' && p.cat !== state.cat) return false;
      if ((state.openOnly || state.late) && !isOpenNow(p)) return false;
      if (state.late && !(p.always || (closeMinutesOf(p, nowKST()) || 0) > 24 * 60)) return false;
      if (state.favOnly && !favs.has(p.id)) return false;
      if (state.docdoc && !p.ddocdoc) return false;
      if (state.infant && !p.infantCheckup) return false;
      if (state.flu && !p.fluShot) return false;
      if (state.cat === 'medical' && state.medDept !== 'all' && !(p.depts || []).includes(state.medDept)) return false;
      return true;
    });
    if (q) {
      const exact = list.filter((p) => haystack(p).includes(q));
      const syn = SYN[q] || [];
      if (exact.length >= 3 || !syn.length) {
        list = exact;
      } else {
        const ids = new Set(exact.map((p) => p.id));
        const near = list.filter((p) => !ids.has(p.id) && syn.some((t) => haystack(p).includes(t)));
        list = exact.concat(near);
      }
    }
    const now = nowKST();
    if (isOuting && state.sort === 'pick') {
      return list; // 나들이는 데이터 순서(내포 먼저) 유지
    }
    if (state.sort === 'distance') {
      if (state.geo) list.sort((a, b) => haversine(state.geo, a) - haversine(state.geo, b));
      else list.sort((a, b) => (b.pick ? 1 : 0) - (a.pick ? 1 : 0));
    } else if (state.sort === 'name') {
      list.sort((a, b) => a.name.localeCompare(b.name, 'ko'));
    } else if (state.sort === 'open') {
      list.sort((a, b) => (closeMinutesOf(b, now) || 0) - (closeMinutesOf(a, now) || 0));
    } else if (state.openOnly) {
      list.sort((a, b) => compareByRating(a, b) || (closeMinutesOf(b, now) || 0) - (closeMinutesOf(a, now) || 0));
    } else {
      list.sort(compareByRating);
    }
    return list;
  }

  function viewLife() {
    const list = filteredPlaces();
    const now = nowKST();
    const counts = openCountByCat(now);
    const isOuting = state.cat === 'outing';
    const onlyOpen = (state.openOnly || state.late) && !isOuting;
    const cnt = (k) => DATA.places.filter((p) => p.cat === k).length;
    const mAll = DATA.places.filter((p) => p.cat === 'medical');
    const mDd = mAll.filter((p) => p.ddocdoc).length;
    const mInf = mAll.filter((p) => p.infantCheckup).length;
    const mFlu = mAll.filter((p) => p.fluShot).length;
    const outingCnt = DATA.outing.items.length;
    const cjOuting = DATA.outing.items.filter((p) => p.province === 'chungnam').length;
    return `
    <section class="section" style="margin-top:14px" aria-labelledby="lifeTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">NAEPO LIFE</span><h2 id="lifeTitle">내포 생활정보 <span style="color:#7C8F9F;font-weight:750;font-size:15px">${DATA.places.length}곳</span></h2>
        <span class="sub">식당·맛집 ${cnt('food')} · 카페 ${cnt('cafe')} · 술집·야식 ${cnt('bar')} · 병의원·약국 ${cnt('medical') + cnt('pharmacy')} · 마트 ${cnt('mart')} · 아이랑·나들이 ${outingCnt}(내포 ${cjOuting}) · 생활·행정 ${cnt('life')}</span></div>
      </div>
      <div class="open-banner ${onlyOpen ? 'on' : ''}">
        <button class="open-toggle" type="button" data-action="toggle-open" aria-pressed="${onlyOpen}">
          <span class="ot-dot" aria-hidden="true"></span>
          <span class="ot-text"><strong>${onlyOpen ? '지금 문 연 곳만 보고 있어요' : '지금 문 연 곳만 보기'}</strong><small>${now.clock} 기준 · 내포 ${counts.all}곳 영업 중 (식당 ${counts.food} · 카페 ${counts.cafe} · 술집·야식 ${counts.bar})</small></span>
          <span class="ot-switch" aria-hidden="true"></span>
        </button>
      </div>
      <div class="toolbar">
        <div class="search-box">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg>
          <input id="q" type="search" inputmode="search" placeholder="상호명, 메뉴·업종, 동네, 태그로 검색 (예: 해장국, 의향로)" value="${esc(state.q)}" aria-label="생활정보 검색" autocomplete="off">
          ${state.q ? '<button class="clear-btn" type="button" data-action="clear-q" aria-label="검색어 지우기">✕</button>' : ''}
        </div>
        ${isOuting
          ? `<div class="segmented prov" role="group" aria-label="지역 선택">
              ${PROVINCES.map((r) => `<button class="seg" type="button" data-action="province" data-province="${r.key}" aria-pressed="${state.province === r.key}">${r.label}</button>`).join('')}
            </div>`
          : `<div class="segmented" role="group" aria-label="권역 선택">
              ${REGIONS.map((r) => `<button class="seg" type="button" data-action="region" data-region="${r.key}" aria-pressed="${state.region === r.key}">${r.label}</button>`).join('')}
            </div>`}
        <div class="chips" role="group" aria-label="분류 선택">
          ${CATS.map((c) => `<button class="chip" type="button" data-action="cat" data-cat="${c.key}" aria-pressed="${state.cat === c.key}"><span class="c-emoji">${c.emoji}</span>${c.label}</button>`).join('')}
        </div>
      </div>
      <div class="toolbar-sub">
        ${!isOuting && state.cat === 'medical' ? `<div class="chips mchip-row" role="group" aria-label="병의원 조건">
          <button class="chip mchip ddoc-chip" type="button" data-action="mfilter" data-m="docdoc" aria-pressed="${state.docdoc}"><span class="ddoc-ico" aria-hidden="true">D+</span>똑닥 가능 <b>${mDd}</b></button>
          <button class="chip mchip" type="button" data-action="mfilter" data-m="infant" aria-pressed="${state.infant}"><span class="c-emoji">👶</span>영유아검진 <b>${mInf}</b></button>
          <button class="chip mchip" type="button" data-action="mfilter" data-m="flu" aria-pressed="${state.flu}"><span class="c-emoji">💉</span>독감접종 <b>${mFlu}</b></button>
        </div>
        <div class="chips mchip-row" role="group" aria-label="진료과 선택">
          ${MED_DEPTS.map((d) => {
            const dc = d.key === 'all' ? mAll.length : mAll.filter((p) => (p.depts || []).includes(d.key)).length;
            return `<button class="chip mchip" type="button" data-action="mdept" data-dept="${d.key}" aria-pressed="${state.medDept === d.key}"><span class="c-emoji">${d.emoji}</span>${d.label} <b>${dc}</b></button>`;
          }).join('')}
        </div>` : ''}
        ${isOuting ? '' : `<div class="chips kwrow" role="group" aria-label="빠른 검색">
          <span class="quick-label">빠른 검색</span>
          ${[['🍨', '아이스크림·빙수', 'cafe'], ['🥐', '빵집', 'cafe'], ['🎂', '케이크', 'cafe'], ['🍩', '도넛', 'cafe'], ['🌙', '야간진료', 'medical'], ['💊', '공휴일약국', 'pharmacy'], ['🚑', '응급실', 'medical']].map(([em, kw, cat]) => `<button class="chip kwchip" type="button" data-action="kw" data-kw="${kw}" data-cat="${cat}" aria-pressed="${state.q.trim() === kw}"><span class="c-emoji">${em}</span>${kw}</button>`).join('')}
        </div>`}
        <div class="filter-row">
          ${isOuting ? '' : `<button class="fchip" type="button" data-action="toggle-open" aria-pressed="${onlyOpen}">🟢 지금 문 연 곳 <b style="font-weight:850">${counts.all}</b></button>
          <button class="fchip" type="button" data-action="toggle-late" aria-pressed="${state.late}">🌙 새벽까지 여는 곳</button>`}
          <button class="fchip" type="button" data-action="toggle-fav" aria-pressed="${state.favOnly}">★ 즐겨찾기 ${favs.size ? `<b style="font-weight:850">${favs.size}</b>` : ''}</button>
          <span class="sortsel">
            <label for="sort">정렬</label>
            <select id="sort" aria-label="정렬 방식">
              <option value="pick"${state.sort === 'pick' ? ' selected' : ''}>추천순</option>
              <option value="open"${state.sort === 'open' ? ' selected' : ''}>🌙 늦게까지 여는 순</option>
              <option value="distance"${state.sort === 'distance' ? ' selected' : ''}>📍 가까운 순</option>
              <option value="name"${state.sort === 'name' ? ' selected' : ''}>이름순</option>
            </select>
          </span>
        </div>
      </div>
      <div class="result-line" id="resultLine">${resultText(list)}</div>
      <div class="places-grid" id="placeList">${list.slice(0, state.listLimit).map((p) => placeCard(p)).join('')}</div>
      <div id="listFoot">${list.length ? moreButtonHtml(list) + findMoreBlock() : emptyState()}</div>
      <p class="disclosure" style="margin-top:18px"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>${isOuting ? '나들이 명소의 운영시간·요금은 2026-12-03에 확인한 값이며, 계절·행사에 따라 바뀔 수 있습니다. 방문 전 시설 홈페이지나 전화로 확인하세요.' : '영업시간은 카카오맵·구글맵에서 확인한 공개 정보예요. 자정을 넘겨 여는 술집·야식집도 반영했지만, 방문 전 전화 한 번으로 확인하시면 헛걸음이 없습니다. 배달앱에 안 올라온 동네 가게도 전화번호로 바로 주문할 수 있어요.'}</p>
    </section>`;
  }

  function resultText(list) {
    const bits = [];
    if (state.cat === 'outing') {
      if (state.province !== 'all') bits.push(PROVINCE[state.province]);
    } else {
      if (state.region !== 'all') bits.push(REGION[state.region]);
      if (state.cat !== 'all') bits.push(CAT[state.cat].label);
      if (state.openOnly && !state.late) bits.push('지금 영업 중');
      if (state.late) bits.push('새벽까지 영업');
      if (state.cat === 'medical' && state.medDept !== 'all') bits.push(MED_DEPT[state.medDept]);
      if (state.docdoc) bits.push('똑닥 가능');
      if (state.infant) bits.push('영유아검진');
      if (state.flu) bits.push('독감접종');
    }
    if (state.favOnly) bits.push('즐겨찾기');
    if (state.sort === 'distance' && state.geo) bits.push('가까운 순');
    const now = nowKST();
    const late = state.openOnly && state.cat !== 'outing' ? list.filter((p) => p.always || (closeMinutesOf(p, now) || 0) > 24 * 60).length : 0;
    return `<span><b>${list.length}</b>곳${bits.length ? ' · ' + bits.map(esc).join(' · ') : ''}${late ? ` · 🌙 새벽까지 <b>${late}</b>곳` : ''}</span>
      <span>${state.sort === 'distance' && state.geo ? '내 위치 기준' : `${now.clock} 기준`}</span>`;
  }

  function searchHint() {
    const q = state.q.trim();
    if (q) return q.includes('내포') ? q : q + ' 내포';
    const parts = [];
    if (state.region !== 'all') parts.push(REGION[state.region]);
    if (state.cat !== 'all' && state.cat !== 'outing') parts.push(CAT[state.cat].label.split('·')[0]);
    return parts.length ? ('내포 ' + parts.join(' ')).trim() : '내포 맛집';
  }
  function findMoreBlock() {
    if (state.cat === 'outing') return '';
    const q = searchHint();
    const enc = encodeURIComponent(q);
    const label = esc(q);
    return `<div class="find-more">
      <p>찾는 가게가 아직 없나요? <b>'${label}'</b>로 지도에서 더 찾아보세요.</p>
      <div class="find-more-links">
        <a class="find-btn naver" href="https://map.naver.com/p/search/${enc}" target="_blank" rel="noopener">🟢 네이버 지도에서 '${label}' 더 찾기</a>
        <a class="find-btn kakao" href="https://map.kakao.com/?q=${enc}" target="_blank" rel="noopener">🟡 카카오맵에서 더 찾기</a>
      </div>
    </div>`;
  }
  function emptyState() {
    return `<div class="empty">
      <div class="e-emoji">🔎</div>
      <h3>조건에 맞는 곳이 없어요</h3>
      <p>검색어를 줄이거나 다른 권역·분류를 골라 보세요.</p>
      <button class="cta small" type="button" data-action="reset">필터 초기화</button>
    </div>${findMoreBlock()}`;
  }
  function morePlaces() {
    const grid = document.getElementById('placeList');
    if (!grid) return;
    const list = filteredPlaces();
    const start = state.listLimit;
    const next = list.slice(start, start + LIST_STEP);
    if (!next.length) return;
    grid.insertAdjacentHTML('beforeend', next.map((p) => placeCard(p)).join(''));
    state.listLimit = start + next.length;
    const btn = document.getElementById('moreBtn');
    if (btn) {
      const rest = list.length - state.listLimit;
      if (rest <= 0) btn.parentElement.remove();
      else btn.textContent = `더 보기 (${rest}곳 남음)`;
    }
  }

  function sortDeals(items) {
    const list = items.slice();
    if (state.dealSort === 'discount') list.sort((a, b) => b.discount - a.discount);
    else if (state.dealSort === 'price') list.sort((a, b) => a.price - b.price);
    else list.sort((a, b) => (b.hot ? 1 : 0) - (a.hot ? 1 : 0) || b.discount - a.discount);
    return list;
  }

  function filteredDeals() {
    let list = DATA.deals.items.filter((it) => state.dealCat === 'all' || it.cat === state.dealCat);
    list = sortDeals(list);
    return list;
  }

  function viewDeals() {
    const all = DATA.deals.items;
    const todays = all.filter((d) => d.date === DATA.deals.updated);
    const top = sortDeals(todays)[0] || sortDeals(all)[0];
    const list = filteredDeals();
    const cnt = (k) => all.filter((d) => k === 'all' || d.cat === k).length;
    return `
    <section class="section" style="margin-top:14px" aria-labelledby="dealsTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">COUPANG PARTNERS</span><h2 id="dealsTitle">🔥 오늘의 쿠팡 특가</h2><span class="sub">${esc(DATA.deals.updatedLabel || '2026년 12월 2일')} 확인 · ${all.length}건 · 쿠팡 화면에서 직접 확인한 상품</span></div>
      </div>

      <div class="deal-hero">
        <div>
          <div class="deal-hero-top">TODAY'S BEST · ${esc((top.date || '').slice(5).replace('-', '/'))}</div>
          <h3>${esc(top.name)}</h3>
          <p class="lead">${esc((top.features || []).slice(0, 3).join(' · '))}</p>
          <div class="deal-price">
            <span class="pct">${top.discount}%</span>
            <span class="now">${won(top.price)}</span>
            <s>${won(top.original)}</s>
          </div>
        </div>
        <div class="deal-hero-side">
          <span class="deal-hero-emoji" aria-hidden="true">${top.emoji || '🛍️'}</span>
          <a class="cta" href="${esc(top.link)}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 최저가 보기
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg>
          </a>
        </div>
      </div>

      <p class="disclosure"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg><span>${esc(DATA.deals.disclosure)}</span></p>

      <div class="deal-toolbar">
        <div class="chips" role="group" aria-label="특가 카테고리">
          ${DEAL_CATS.map((c) => `<button class="chip" type="button" data-action="deal-cat" data-cat="${c.key}" aria-pressed="${state.dealCat === c.key}"><span class="c-emoji">${c.emoji}</span>${c.label} <b>${cnt(c.key)}</b></button>`).join('')}
        </div>
        <div class="deal-sorts" role="group" aria-label="정렬">
          ${DEAL_SORTS.map((s) => `<button class="seg" type="button" data-action="deal-sort" data-sort="${s.key}" aria-pressed="${state.dealSort === s.key}">${s.label}</button>`).join('')}
        </div>
      </div>

      <div class="result-line" id="dealLine"><span><b>${list.length}</b>건 · ${DEAL_CAT[state.dealCat].label} · ${DEAL_SORTS.find((s) => s.key === state.dealSort).label}</span><span>가격은 확인 시점 기준</span></div>

      <div class="deal-grid" id="dealList">${list.map(dealCard).join('')}</div>

      <p class="disclosure" style="margin-top:14px"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>${esc(DATA.deals.priceNote)}</p>

      <a class="archive-item" href="https://tongki-daily.tistory.com" target="_blank" rel="noopener" style="margin-top:14px;background:#EAF1F8;border-color:#D3E0EE">
        <div class="a-main"><strong>통키의 데일리 브리핑 (티스토리)</strong><small>매일 아침 쿠팡최저가와 내포 소식을 글로 정리해요</small></div>
        <div class="a-price"><b>바로가기 ↗</b></div>
      </a>
      <a class="archive-item" href="https://x.com/tongki_deal" target="_blank" rel="noopener" style="margin-top:8px;background:#F3F6FB;border-color:#D8E2F0">
        <div class="a-main"><strong>통키 핫딜·최저가 (X)</strong><small>매일 아침·저녁 쿠팡 최저가와 핫딜을 실시간으로 올려요</small></div>
        <div class="a-price"><b>바로가기 ↗</b></div>
      </a>
    </section>`;
  }

  function viewNews() {
    const all = DATA.news.items;
    const cyMode = state.newsFilter === 'cheongyak';
    const urbanMode = state.newsFilter === 'urban';
    const urbanGroups = DEV_CATS.map((c) => ({
      ...c,
      items: all.filter((n) => n.devCat === c.key).sort((a, b) => (a.rank || 99) - (b.rank || 99))
    })).filter((g) => g.items.length);
    const list = all.filter((n) => matchNewsFilter(n, state.newsFilter))
      .sort(cyMode
        ? (a, b) => String(a.date).localeCompare(String(b.date))
        : (a, b) => String(b.date).localeCompare(String(a.date)));
    const cnt = (k) => all.filter((n) => matchNewsFilter(n, k)).length;
    return `
    <section class="section" style="margin-top:14px" aria-labelledby="newsPageTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">NAEPO NOW</span><h2 id="newsPageTitle">내포 소식 · 혜택</h2><span class="sub">${urbanMode ? `도시개발 ${cnt('urban')}건 · 개발 확정 ${cnt('confirmed')}건 · 추진·검토 ${cnt('planned')}건` : `개발 ${cnt('dev')}건 · 청약·분양 ${cnt('cheongyak')}건 · 공연·행사·혜택 ${cnt('life')}건`}</span></div>
      </div>
      <div class="chips" role="group" aria-label="소식 분류" style="margin-top:0">
        ${NEWS_FILTERS.map((f) => `<button class="chip" type="button" data-action="news-filter" data-filter="${f.key}" aria-pressed="${state.newsFilter === f.key}"><span class="c-emoji">${f.emoji}</span>${f.label} <b style="font-weight:850">${cnt(f.key)}</b></button>`).join('')}
      </div>
      ${cyMode ? '<p class="cy-note">🏢 청약홈(아파트·오피스텔)과 LH 청약플러스(공공임대) 공고를 확인해 정리했어요. 발표·계약일이 가까운 순서입니다.</p>' : ''}
      ${urbanMode ? `<p class="cy-note dev-note">🏙 내포신도시 도시개발 사업 <b>${cnt('urban')}건</b>을 분야별로 정리했어요. 공사 중이거나 인허가를 마친 사업은 <b>개발 확정</b>, 계획·협의 단계는 <b>추진·검토</b>로 표시했습니다. 2026년 12월 9일 확인 기준이며, 일정은 인허가·예산 절차에 따라 바뀔 수 있습니다.</p>` : ''}
      ${urbanMode ? urbanGroups.map((g) => `
      <div class="dev-group">
        <h3 class="dev-group-head"><span class="dg-emoji" aria-hidden="true">${g.emoji}</span>${esc(g.label)}<small>${g.items.length}건</small></h3>
        <div class="news-grid">${g.items.map(newsCard).join('')}</div>
      </div>`).join('') : `<div class="news-grid" style="margin-top:14px">${list.map(newsCard).join('')}</div>`}
      <p class="disclosure" style="margin-top:16px"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>개발 소식은 내포신도시·충남도·국토교통부 보도자료와 고시, 언론 보도로 확인한 내용만 실었어요. 청약·분양 일정은 청약홈과 LH 청약플러스 공고를 기준으로 2026년 12월 9일에 확인한 값이며, 공고 정정이나 사업 진행 상황에 따라 발표·계약일과 세대수가 바뀔 수 있습니다. 신청 전에 공고문 원문을 꼭 확인해 주세요. 사업 일정은 인허가·보상 절차에 따라 바뀔 수 있습니다. 공연·행사 일정도 주최 측 사정으로 바뀔 수 있으니 예매 전 공식 공지를 확인해 주세요.</p>
    </section>`;
  }

  function busCard(b) {
    const first = b.first ? `<b>${esc(b.first)}</b>` : '<b class="dim">확인 필요</b>';
    const last = b.last ? `<b>${esc(b.last)}</b>` : '<b class="dim">확인 필요</b>';
    const telNo = b.phone || (b.group === 'call' ? (DATA.bus.callPhone || '') : '');
    const telDigits = telNo ? String(telNo).replace(/[^0-9+]/g, '') : '';
    const callBlock = telNo ? `<a class="cta small call wide" href="tel:${esc(telDigits)}" data-action="tel">📞 콜버스 전화 호출 (${esc(telNo)})</a>` : '';
    const rev = b.reverse && (b.reverse.first || b.reverse.last)
      ? `<div class="bus-rev"><span>${esc(b.reverse.from)} → ${esc(b.reverse.to)}</span><b>${esc(b.reverse.first || '—')} ~ ${esc(b.reverse.last || '—')}</b></div>` : '';
    const busQuery = b.group === 'call' ? '내포 콜버스' : `내포 ${b.no}번 버스`;
    // 네이버지도 앱 /search/bus 스킴은 순수 버스 번호만 넣어야 장소(도로명) 검색으로 빠지지 않습니다.
    const naverAppQuery = b.group === 'call' ? '내포 콜버스' : String(b.no);
    const naverFallback = `https://m.map.naver.com/bus/search?query=${encodeURIComponent(b.group === 'call' ? '내포 콜버스' : '내포 ' + b.no)}`;
    const naverBusUrl = b.group === 'call' ? naverFallback : naverBusAppHref(naverAppQuery, naverFallback);
    // 카카오맵 모바일 버스 검색: 모바일에서 앱 또는 카카오맵 모바일 노선 상세로 연결됩니다.
    const kakaoBusUrl = isMobileDevice()
      ? `https://m.map.kakao.com/actions/searchView?q=${encodeURIComponent(busQuery)}`
      : (b.links && b.links.kakao ? b.links.kakao : `https://map.kakao.com/?q=${encodeURIComponent(busQuery)}`);
    const onBusFav = busFavs.has(String(b.no));
    return `<article class="bus-card">
      <div class="bus-head">
        <span class="bus-no${String(b.no).length > 3 ? ' wide' : ''}">${esc(b.no)}</span>
        <div class="bus-title">
          <strong>${esc(b.name)}</strong>
          <small>${esc(b.type || '')}${b.fare ? ' · ' + esc(b.fare) : ''}</small>
        </div>
        <button class="fav-btn" type="button" data-action="bus-fav" data-no="${esc(b.no)}" aria-pressed="${onBusFav}" aria-label="${esc(b.name)} 즐겨찾기" title="${onBusFav ? '즐겨찾기 해제' : '상단 고정 즐겨찾기'}" style="margin-left:auto;position:static;flex-shrink:0">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.4l2.7 5.5 6 .9-4.3 4.2 1 6-5.4-2.8L6.6 20l1-6L3.3 9.8l6-.9z"/></svg>
        </button>
      </div>
      <div class="bus-route"><span class="dot from"></span>${esc(b.from)}<span class="arrow">→</span>${esc(b.to)}<span class="dot to"></span></div>
      ${(b.via || []).length ? `<div class="bus-via">${b.via.map((v) => `<span>${esc(v)}</span>`).join('')}</div>` : ''}
      <div class="bus-times">
        <div class="bt"><small>첫차</small>${first}</div>
        <div class="bt"><small>막차</small>${last}</div>
        <div class="bt"><small>배차</small><b class="sm">${b.interval ? esc(b.interval) : 'BIS 확인'}</b></div>
      </div>
      ${rev}
      ${telNo ? `<div class="bus-callno"><span aria-hidden="true">☎</span> 콜센터 <a href="tel:${esc(telDigits)}" data-action="tel">${esc(telNo)}</a></div>` : ''}
      ${b.note ? `<p class="bus-note">${esc(b.note)}</p>` : ''}
      <div class="bus-actions">
        ${callBlock}
        <a class="cta small naver" href="${esc(naverBusUrl)}"${b.group !== 'call' && isAndroidDevice() ? '' : ' target="_blank" rel="noopener"'}>네이버지도 노선</a>
        <a class="cta small kakao" href="${esc(kakaoBusUrl)}" target="_blank" rel="noopener">카카오맵 노선</a>
      </div>
    </article>`;
  }

  /* ── 버스 검색 ── */
  function busTokens() {
    return state.busQ.trim().toLowerCase().split(/\s+/).filter(Boolean);
  }
  function busMatch(b, tokens) {
    if (!tokens.length) return true;
    const hay = [b.no, b.name, b.from, b.to, b.type || '', (b.via || []).join(' ')].join(' ').toLowerCase();
    return tokens.every((t) => hay.includes(t));
  }
  function busScore(b, q) {
    if (!q) return 0;
    const no = String(b.no).toLowerCase();
    if (no === q) return 0;
    if (no.startsWith(q)) return 1;
    const ends = (String(b.from) + ' ' + String(b.to)).toLowerCase();
    if (ends.includes(q)) return 2;
    return 3;
  }
  function busGroupCount(key) {
    const items = (DATA.bus && DATA.bus.items) || [];
    return key === 'all' ? items.length : items.filter((b) => b.group === key).length;
  }
  function busResultsHtml() {
    const bus = DATA.bus;
    const tokens = busTokens();
    const q = state.busQ.trim().toLowerCase();
    const list = ((bus.items || []).filter((b) => busMatch(b, tokens)))
      .filter((b) => state.busGroup === 'all' || b.group === state.busGroup);
    if (!list.length) {
      return `<div class="bus-empty"><strong>‘${esc(state.busQ.trim())}’에 맞는 노선이 없어요</strong><small>번호(예: 1001)나 동네 이름(예: 내포, 삽교)으로 다시 찾아보세요.</small></div>`;
    }
    const groups = (bus.groups || []).filter((g) => state.busGroup === 'all' || g.key === state.busGroup);
    return groups.map((g) => {
      const rows = list.filter((b) => b.group === g.key).sort((a, b2) => busScore(a, q) - busScore(b2, q));
      if (!rows.length) return '';
      return `<section class="section bus-group" style="margin-top:26px">
          <div class="section-head"><div class="titles"><span class="eyebrow">${esc(g.emoji)}</span><h2 style="font-size:19px">${esc(g.label)} <span style="color:#7C8F9F;font-weight:750;font-size:14px">${rows.length}개 노선</span></h2><span class="sub">${esc(g.desc || '')}</span></div></div>
          <div class="bus-grid">${rows.map(busCard).join('')}</div>
        </section>`;
    }).join('');
  }
  function refreshBusResults() {
    const box = $('#busResults');
    if (box) box.innerHTML = busResultsHtml();
  }

  function viewBus() {
    const bus = DATA.bus;
    const favBuses = (bus.items || []).filter((b) => busFavs.has(String(b.no)));
    const total = (bus.items || []).length;
    return `
    <section class="section" style="margin-top:14px" aria-labelledby="busTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">NAEPO BUS</span><h2 id="busTitle">🚌 내포 버스정보</h2><span class="sub">내포신도시를 지나는 순환·시내·예산·시외버스 ${total}개 노선의 첫차·막차와 실시간 조회 링크 · ☆ 누르면 맨 위에 고정돼요</span></div>
      </div>

      <div class="bus-quick">
        ${(bus.quickLinks || []).map((l, i) => {
          const tone = l.tone || (i === 0 ? 'primary' : 'line');
          return `<a class="bus-quick-btn ${esc(tone)}" href="${esc(l.url)}" target="_blank" rel="noopener"><strong>${esc(l.label)}</strong><small>${esc(l.sub || '')}</small></a>`;
        }).join('')}
      </div>

      <div class="toolbar" style="margin-top:16px">
        <div class="search-box">
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg>
          <input id="busQ" type="search" inputmode="search" placeholder="노선 번호·출발지·경유지 검색 (예: 1001, 내포, 삽교)" value="${esc(state.busQ)}" aria-label="버스 노선 검색" autocomplete="off">
          ${state.busQ ? '<button class="clear-btn" type="button" data-action="bus-clear" aria-label="검색어 지우기">✕</button>' : ''}
        </div>
        <div class="chips bus-groups" role="group" aria-label="노선 구분" style="margin-top:12px">
          ${BUS_GROUPS.map((g) => `<button class="chip" type="button" data-action="bus-group" data-group="${g.key}" aria-pressed="${state.busGroup === g.key}"><span class="c-emoji">${g.emoji}</span>${g.label} <b style="font-weight:850">${busGroupCount(g.key)}</b></button>`).join('')}
        </div>
      </div>

      ${favBuses.length ? `<section class="section bus-group bus-fav-group" style="margin-top:20px">
        <div class="section-head"><div class="titles"><span class="eyebrow">⭐ PINNED</span><h2 style="font-size:19px">내 즐겨찾기 버스 <span style="color:#E87D14;font-weight:750;font-size:14px">${favBuses.length}개 노선</span></h2><span class="sub">별표를 눌러 상단에 고정한 노선이에요</span></div></div>
        <div class="bus-grid">${favBuses.map(busCard).join('')}</div>
      </section>` : ''}

      ${state.busGroup === 'call' ? `
      <div class="bus-call">
        <div class="bc-copy">
          <span class="bc-emoji" aria-hidden="true">📞</span>
          <div><strong>버스가 없는 마을은 마중버스로</strong><small>마중버스 041-641-6107 · 평일 09:00~18:00 운행 · 당일 전화 예약</small></div>
        </div>
        <a class="bc-tel" href="tel:0416416107" data-action="tel">📞 마중버스 예약 (041-641-6107)</a>
      </div>` : ''}

      <div id="busResults">${busResultsHtml()}</div>

      <div class="bus-tips">
        <h3>🚏 타기 전에 이것만은</h3>
        <ul>${(bus.tips || []).map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
        <p class="bus-src">${esc(bus.source || '')}</p>
      </div>
    </section>`;
  }

  /* ── 할인·이벤트 ── */
  function benefitCatCount(key) {
    const items = (DATA.benefits && DATA.benefits.items) || [];
    return key === 'all' ? items.length : items.filter((b) => b.category === key).length;
  }
  function benefitCard(b) {
    const cat = BENEFIT_CATS.find((c) => c.key === b.category) || BENEFIT_CATS[0];
    return `<article class="benefit-card ${esc(b.category)}">
      <div class="bcard-top">
        <span class="bcat-pill ${esc(b.category)}">${cat.emoji} ${esc(cat.label)}</span>
        <span class="bbrand">${esc(b.brand)}</span>
        ${b.badge ? `<span class="bbadge">${esc(b.badge)}</span>` : ''}
      </div>
      <h3 class="bcard-title">${b.emoji ? `<span aria-hidden="true">${b.emoji}</span> ` : ''}${esc(b.title)}</h3>
      <p class="bcard-summary">${esc(b.summary)}</p>
      <dl class="bcard-meta">
        <div><dt>기간</dt><dd>${esc(b.period)}</dd></div>
        <div><dt>조건</dt><dd>${esc(b.condition)}</dd></div>
      </dl>
      <div class="bcard-foot">
        <span class="bsrc">${esc(b.source || '')} · ${esc(b.updatedAt || '')} 확인</span>
        <a class="bcard-link" href="${esc(b.url)}" target="_blank" rel="noopener">공식 안내 보기 ↗</a>
      </div>
    </article>`;
  }
  function viewBenefits() {
    const all = (DATA.benefits && DATA.benefits.items) || [];
    const list = state.benefitCat === 'all' ? all : all.filter((b) => b.category === state.benefitCat);
    return `
    <section class="section benefit-page" aria-labelledby="benefitTitle">
      <div class="section-head">
        <div class="titles"><span class="eyebrow">BENEFIT · 12월</span><h2 id="benefitTitle">🏷️ 이번 달 할인·이벤트</h2><span class="sub">${BENEFIT_CATS.filter((c) => c.key !== 'all').map((c) => `${c.label} ${benefitCatCount(c.key)}건`).join(' · ')}</span></div>
      </div>
      <div class="chips benefit-chips" role="group" aria-label="할인·이벤트 분류">
        ${BENEFIT_CATS.map((c) => `<button class="chip" type="button" data-action="benefit-cat" data-cat="${c.key}" aria-pressed="${state.benefitCat === c.key}"><span class="c-emoji">${c.emoji}</span>${c.label} <b>${benefitCatCount(c.key)}</b></button>`).join('')}
      </div>
      <p class="benefit-updated">${esc((DATA.benefits && DATA.benefits.updatedLabel) || '12월 5일')} 확인 · ${esc((DATA.benefits && DATA.benefits.sourceNote) || '')}</p>
      <div class="benefit-grid">${list.map(benefitCard).join('') || '<p class="result-line">이 분류의 혜택이 아직 없어요.</p>'}</div>
      <p class="disclosure" style="margin-top:16px"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>할인율·기간·대상은 브랜드 사정으로 바뀔 수 있습니다. 결제 전에 공식 안내의 조건과 재고를 한 번 더 확인하세요.</p>
    </section>`;
  }

  /* ── render ── */
  function render() {
    if (!DATA) return;
    const view = $('#view');
    const html = { home: viewHome, deals: viewDeals, life: viewLife, news: viewNews, bus: viewBus, festivals: viewFestivals, gas: viewGas, benefits: viewBenefits }[state.tab]();
    view.innerHTML = html;
    view.classList.remove('enter');
    void view.offsetWidth;
    view.classList.add('enter');
    document.body.dataset.tab = state.tab;

    $$('.tab, .htab').forEach((a) => {
      if (a.dataset.tab === state.tab) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });

    const slot = $('#ribbon');
    if (state.tab === 'home') {
      const top = DATA.deals.items
        .filter((d) => d.date === DATA.deals.updated)
        .sort((a, b) => b.discount - a.discount)[0];
      slot.innerHTML = top ? `<button class="ribbon" type="button" data-action="go" data-tab="deals" aria-label="오늘의 쿠팡 특가 보기">
        <span class="ribbon-flame" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12.2 2.5c.4 3-1.2 4.4-2.6 5.9C8.1 9.9 7 11.6 7 14a5.2 5.2 0 0010.4 0c0-2.2-1-3.8-2.2-5.2-.5 1.1-1.1 1.7-1.9 2.1.4-3.2-.2-6-.9-7.4-.3-.7-.5-1-.2-1z" fill="#FFC08A" stroke="none"/></svg></span>
        <span class="ribbon-copy">
          <small>오늘의 쿠팡 특가</small>
          <strong>${esc(top.name)} <em>${won(top.price)}</em></strong>
        </span>
        <span class="ribbon-side">
          <span class="ribbon-pct">${top.discount}%</span>
          <span class="ribbon-go">보러가기 <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></span>
        </span>
      </button>` : '';
    } else {
      slot.innerHTML = '';
    }
    syncChrome();
    updateFavCount();
  }

  /* 상단 헤더 높이를 재서 '오늘의 쿠팡 특가' 바를 그 바로 아래에 고정한다 */
  function syncChrome() {
    const tb = $('#topbar');
    if (!tb) return;
    const h = Math.round(tb.getBoundingClientRect().height);
    if (h > 0) document.documentElement.style.setProperty('--topbar-h', h + 'px');
  }
  window.addEventListener('resize', syncChrome);
  window.addEventListener('orientationchange', syncChrome);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(syncChrome).catch(() => {});
  function onScroll() {
    document.body.classList.toggle('is-scrolled', window.scrollY > 6);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  function updateFavCount() {
    const el = $('#favCount');
    if (!el) return;
    el.textContent = String(favs.size);
    el.hidden = favs.size === 0;
    $$('[data-action="toggle-fav"]').forEach((b) => {
      b.setAttribute('aria-pressed', String(state.favOnly));
      b.innerHTML = `★ 즐겨찾기 ${favs.size ? `<b style="font-weight:850">${favs.size}</b>` : ''}`;
    });
  }

  function refreshList() {
    resetLimit();
    const list = filteredPlaces();
    const box = $('#placeList');
    const line = $('#resultLine');
    const foot = $('#listFoot');
    if (box) box.innerHTML = list.slice(0, state.listLimit).map((p) => placeCard(p)).join('');
    if (line) line.innerHTML = resultText(list);
    if (foot) foot.innerHTML = list.length ? moreButtonHtml(list) + findMoreBlock() : emptyState();
  }
  function moreButtonHtml(list) {
    const rest = list.length - state.listLimit;
    if (rest <= 0) return '';
    return `<div class="more-wrap"><button class="cta line" id="moreBtn" type="button" data-action="more">더 보기 (${rest}곳 남음)</button></div>`;
  }

  function refreshDeals() {
    const list = filteredDeals();
    const box = $('#dealList');
    const line = $('#dealLine');
    if (box) box.innerHTML = list.map(dealCard).join('');
    if (line) line.innerHTML = `<span><b>${list.length}</b>건 · ${DEAL_CAT[state.dealCat].label} · ${DEAL_SORTS.find((s) => s.key === state.dealSort).label}</span><span>가격은 확인 시점 기준</span>`;
    $$('[data-action="deal-cat"]').forEach((b) => b.setAttribute('aria-pressed', String(state.dealCat === b.dataset.cat)));
    $$('[data-action="deal-sort"]').forEach((b) => b.setAttribute('aria-pressed', String(state.dealSort === b.dataset.sort)));
  }

  /* ── toast ── */
  let toastTimer;
  function toast(msg) {
    const t = $('#toast');
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove('show'), 2800);
  }

  /* ── sheet / modal ── */
  function findPlace(id) {
    return DATA.places.find((x) => x.id === id) || DATA.outing.items.find((x) => x.id === id);
  }
  function openSheet(id) {
    const p = findPlace(id);
    if (!p) return;
    $('#sheet').innerHTML = placeSheet(p);
    $('#sheetWrap').hidden = false;
    document.body.style.overflow = 'hidden';
    const btn = $('.sheet-close');
    if (btn) btn.focus();
  }
  function closeSheet() {
    $('#sheetWrap').hidden = true;
    document.body.style.overflow = '';
  }
  function openModal() {
    $('#modalWrap').hidden = false;
    document.body.style.overflow = 'hidden';
  }
  function closeModal() {
    $('#modalWrap').hidden = true;
    document.body.style.overflow = '';
  }

  /* ── favorites ── */
  function toggleFav(id) {
    if (favs.has(id)) favs.delete(id); else favs.add(id);
    try { localStorage.setItem(FAV_KEY, JSON.stringify(Array.from(favs))); } catch (e) {}
    $$(`[data-action="fav"][data-id="${CSS.escape(id)}"]`).forEach((b) => {
      const on = favs.has(id);
      b.setAttribute('aria-pressed', String(on));
      if (b.classList.contains('fav-btn')) b.setAttribute('aria-label', (on ? '즐겨찾기 해제: ' : '즐겨찾기: ') + id);
      if (b.classList.contains('cta')) b.textContent = on ? '★ 즐겨찾기 해제' : '☆ 즐겨찾기에 저장';
    });
    updateFavCount();
    if (state.favOnly) refreshList();
    const p = findPlace(id);
    toast(favs.has(id) ? `${p ? p.name : '이곳'}을(를) 즐겨찾기에 저장했어요` : '즐겨찾기에서 뺐어요');
  }

  function toggleBusFav(no) {
    const key = String(no);
    if (busFavs.has(key)) busFavs.delete(key); else busFavs.add(key);
    try { localStorage.setItem(BUS_FAV_KEY, JSON.stringify(Array.from(busFavs))); } catch (e) {}
    const b = (DATA && DATA.bus && DATA.bus.items || []).find((it) => String(it.no) === key);
    render();
    toast(busFavs.has(key) ? `${b ? b.name : key + '번'}을(를) 버스 탭 상단에 고정했어요` : `${b ? b.name : key + '번'} 고정을 해제했어요`);
  }

  /* ── geolocation ── */
  function askGeo(thenSort = true) {
    if (!navigator.geolocation) {
      toast('이 브라우저에서는 위치를 쓸 수 없어요. 권역 필터를 이용해 주세요.');
      return;
    }
    toast('현재 위치를 확인하는 중…');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        state.geo = { lat: pos.coords.latitude, lng: pos.coords.longitude };
        state.geoAsked = true;
        if (thenSort) state.sort = 'distance';
        if (state.tab !== 'life') go('life'); else render();
        toast('내 위치에서 가까운 순으로 정렬했어요');
      },
      (err) => {
        state.geoAsked = true;
        const denied = err && err.code === 1;
        toast(denied
          ? '위치 권한이 꺼져 있어요. 브라우저 설정에서 위치를 허용하면 가까운 순으로 볼 수 있어요.'
          : '위치를 확인하지 못했어요. 잠시 후 다시 시도하거나 권역 필터를 이용해 주세요.');
        if (state.tab === 'life') render();
      },
      { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 }
    );
  }

  /* ── events ── */
  document.addEventListener('click', (e) => {
    const el = e.target.closest('[data-action]');
    if (!el) return;
    const a = el.dataset.action;
    if (a === 'go') {
      e.preventDefault();
      const opts = {};
      if (el.dataset.cat) opts.cat = el.dataset.cat;
      if (el.dataset.open) opts.open = true;
      if (el.dataset.fav) opts.fav = true;
      if (el.dataset.late) { opts.open = true; opts.late = true; }
      if (el.dataset.filter) opts.filter = el.dataset.filter;
      go(el.dataset.tab, opts);
    } else if (a === 'fav') {
      e.preventDefault();
      toggleFav(el.dataset.id);
    } else if (a === 'bus-fav') {
      e.preventDefault();
      toggleBusFav(el.dataset.no);
    } else if (a === 'open-place') {
      e.preventDefault();
      openSheet(el.dataset.id);
    } else if (a === 'close-sheet') {
      closeSheet();
    } else if (a === 'close-modal') {
      closeModal();
    } else if (a === 'copy-url') {
      const url = 'https://naepo-pick.github.io/?v=2';
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(() => {
          toast('내포픽 주소를 복사했어요! 브라우저에 붙여넣어 주세요.');
        }).catch(() => {
          const ta = document.createElement('textarea');
          ta.value = url;
          ta.style.position = 'fixed';
          ta.style.opacity = '0';
          document.body.appendChild(ta);
          ta.select();
          try { document.execCommand('copy'); } catch (_) {}
          document.body.removeChild(ta);
          toast('내포픽 주소를 복사했어요! 브라우저에 붙여넣어 주세요.');
        });
      } else {
        const ta = document.createElement('textarea');
        ta.value = url;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); } catch (_) {}
        document.body.removeChild(ta);
        toast('내포픽 주소를 복사했어요! 브라우저에 붙여넣어 주세요.');
      }
    } else if (a === 'more') {
      e.preventDefault();
      morePlaces();
    } else if (a === 'region') {
      state.region = el.dataset.region;
      resetLimit();
      render();
    } else if (a === 'province') {
      state.province = el.dataset.province;
      resetLimit();
      render();
    } else if (a === 'cat') {
      state.cat = el.dataset.cat;
      if (state.cat === 'outing') { state.openOnly = false; state.late = false; }
      if (state.cat !== 'medical') { state.docdoc = false; state.infant = false; state.flu = false; state.medDept = 'all'; }
      resetLimit();
      render();
    } else if (a === 'mfilter') {
      const k = el.dataset.m;
      state[k] = !state[k];
      resetLimit();
      render();
    } else if (a === 'mdept') {
      state.medDept = el.dataset.dept || 'all';
      resetLimit();
      render();
    } else if (a === 'kw') {
      state.q = el.dataset.kw || '';
      state.cat = el.dataset.cat || 'cafe';
      resetLimit();
      render();
    } else if (a === 'bus-group') {
      state.busGroup = el.dataset.group;
      $$('[data-action="bus-group"]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.group === state.busGroup)));
      refreshBusResults();
    } else if (a === 'deal-cat') {
      state.dealCat = el.dataset.cat;
      refreshDeals();
    } else if (a === 'deal-sort') {
      state.dealSort = el.dataset.sort;
      refreshDeals();
    } else if (a === 'toggle-open') {
      state.openOnly = !state.openOnly;
      if (!state.openOnly) state.late = false;
      resetLimit();
      render();
    } else if (a === 'toggle-late') {
      state.late = !state.late;
      if (state.late) state.openOnly = true;
      resetLimit();
      render();
    } else if (a === 'toggle-fav') {
      state.favOnly = !state.favOnly;
      resetLimit();
      render();
    } else if (a === 'news-filter') {
      state.newsFilter = el.dataset.filter;
      render();
    } else if (a === 'fest-region') {
      state.festRegion = el.dataset.region;
      render();
    } else if (a === 'benefit-cat') {
      state.benefitCat = el.dataset.cat;
      render();
    } else if (a === 'gas-prod') {
      state.gasProduct = el.dataset.prod;
      state.gasLimit = 40;
      render();
    } else if (a === 'gas-gu') {
      state.gasGu = el.dataset.gu;
      state.gasLimit = 40;
      render();
    } else if (a === 'gas-rad') {
      const r = Number(el.dataset.rad) || 0;
      state.gasRadius = r;
      state.gasLimit = 40;
      if (r && !state.geo) { askGeoForGas(); return; }
      render();
    } else if (a === 'gas-more') {
      state.gasLimit += 40;
      render();
    } else if (a === 'toggle-fest-ongoing') {
      state.festOngoing = !state.festOngoing;
      render();
    } else if (a === 'bus-clear') {
      state.busQ = '';
      render();
      const bq = $('#busQ');
      if (bq) bq.focus();
    } else if (a === 'clear-q') {
      state.q = '';
      resetLimit();
      render();
      const q = $('#q');
      if (q) q.focus();
    } else if (a === 'reset') {
      Object.assign(state, { q: '', region: 'all', cat: 'all', sort: 'pick', openOnly: false, favOnly: false, late: false, province: 'all', busQ: '', busGroup: 'all' });
      resetLimit();
      render();
    } else if (a === 'install') {
      openModal();
      prepareInstallModal();
    } else if (a === 'geo') {
      askGeo(true);
    } else if (a === 'tel') {
      /* let the browser handle tel: */
    } else if (a === 'tmap') {
      /* PC 브라우저에서는 tmap:// 앱이 없어 조용히 무시되므로 안내한다 */
      if (!isMobileDevice()) {
        e.preventDefault();
        toast('티맵은 스마트폰 앱에서만 열려요. 카카오맵이나 네이버지도를 눌러 주세요.');
      }
    }
  });

  document.addEventListener('input', (e) => {
    if (e.target && e.target.id === 'busQ') {
      state.busQ = e.target.value;
      const holder = e.target.parentElement;
      const clear = holder.querySelector('.clear-btn');
      if (state.busQ && !clear) {
        holder.insertAdjacentHTML('beforeend', '<button class="clear-btn" type="button" data-action="bus-clear" aria-label="검색어 지우기">✕</button>');
      } else if (!state.busQ && clear) {
        clear.remove();
      }
      refreshBusResults();
      return;
    }
    if (e.target && e.target.id === 'q') {
      state.q = e.target.value;
      const clear = $('.clear-btn');
      if (state.q && !clear) {
        e.target.parentElement.insertAdjacentHTML('beforeend', '<button class="clear-btn" type="button" data-action="clear-q" aria-label="검색어 지우기">✕</button>');
      } else if (!state.q && clear) {
        clear.remove();
      }
      refreshList();
    }
  });

  document.addEventListener('change', (e) => {
    if (e.target && e.target.id === 'sort') {
      const v = e.target.value;
      if (v === 'distance' && !state.geo) { askGeo(true); return; }
      state.sort = v;
      render();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (!$('#sheetWrap').hidden) closeSheet();
      else if (!$('#modalWrap').hidden) closeModal();
    }
  });

  /* ── 홈 화면 설치 ── */
  const INSTALL_URL = 'https://naepo-pick.github.io/?v=2';

  function isIOSDevice() {
    const ua = navigator.userAgent || '';
    return /iPhone|iPad|iPod/i.test(ua) || (navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1);
  }
  function isInAppBrowser() {
    const ua = navigator.userAgent || '';
    return /KAKAOTALK|NAVER\(inapp\)|Instagram|FBAN|FBAV|Line\/|DaumApps|everytime|Pickle\//i.test(ua);
  }
  function isStandalone() {
    try {
      if (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) return true;
    } catch (e) {}
    return navigator.standalone === true;
  }
  function installEnv() {
    const ua = navigator.userAgent || '';
    if (isInAppBrowser()) return isIOSDevice() ? 'ios' : 'inapp';
    if (isIOSDevice()) return 'ios';
    if (!isMobileDevice()) return 'pc';
    if (/SamsungBrowser/i.test(ua)) return 'samsung';
    if (/NAVER/i.test(ua)) return 'naver';
    return 'chrome';
  }

  function copyInstallUrl() {
    const done = () => toast('내포픽 주소를 복사했어요! 브라우저에 붙여넣어 주세요.');
    const legacy = () => {
      const ta = document.createElement('textarea');
      ta.value = INSTALL_URL;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); } catch (_) {}
      document.body.removeChild(ta);
      done();
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(INSTALL_URL).then(done).catch(legacy);
    } else {
      legacy();
    }
  }

  /* 앱(카카오톡·네이버·인스타 등) 안 브라우저면 크롬/사파리로 넘겨 바로 설치하게 한다 */
  function openInBrowserForInstall() {
    if (isAndroidDevice()) {
      const hostPath = INSTALL_URL.replace(/^https?:\/\//, '');
      const fallback = encodeURIComponent(INSTALL_URL);
      toast('크롬으로 여는 중이에요… 안 열리면 주소를 복사해 붙여넣어 주세요.');
      location.href = `intent://${hostPath}#Intent;scheme=https;package=com.android.chrome;S.browser_fallback_url=${fallback};end`;
      return;
    }
    copyInstallUrl();
    toast('주소를 복사했어요. 사파리 주소창에 붙여넣어 열어 주세요.');
  }

  function prepareInstallModal() {
    const steps = $('#installSteps');
    if (steps) {
      const all = Array.from(steps.querySelectorAll('.install-step'));
      all.forEach((s) => {
        s.classList.remove('is-here');
        const badge = s.querySelector('.step-here');
        if (badge) badge.remove();
        steps.appendChild(s); /* 원래 순서로 되돌린 뒤 */
      });
      const env = installEnv();
      const here = all.find((s) => (s.dataset.env || '').split(' ').indexOf(env) >= 0);
      if (here) {
        here.classList.add('is-here'); /* 이 기기 안내를 맨 위로 */
        here.insertAdjacentHTML('afterbegin', '<span class="step-here">지금 이 기기</span>');
        steps.prepend(here);
      }
    }

    const now = $('#installNow');
    if (!now) return;
    const label = $('#installNowLabel');
    const sub = $('#installNowSub');
    if (isStandalone()) { now.hidden = true; return; }
    if (isInAppBrowser()) {
      now.hidden = false;
      if (label) label.textContent = isAndroidDevice() ? '크롬으로 열어서 설치하기' : '주소 복사해서 설치하기';
      if (sub) sub.textContent = isAndroidDevice() ? '누르면 크롬으로 넘어가요' : '사파리로 열어야 설치돼요';
      return;
    }
    if (window.__deferredInstall) {
      now.hidden = false;
      if (label) label.textContent = '앱으로 설치하기';
      if (sub) sub.textContent = '한 번만 누르면 홈 화면에 추가돼요';
      return;
    }
    now.hidden = true;
  }

  function promptInstall() {
    const ev = window.__deferredInstall;
    if (!ev) { openModal(); return; }
    window.__deferredInstall = null;
    const now = $('#installNow');
    if (now) now.hidden = true;
    try { ev.prompt(); } catch (err) { openModal(); return; }
    if (ev.userChoice && ev.userChoice.then) {
      ev.userChoice.then((choice) => {
        if (choice && choice.outcome === 'accepted') {
          closeModal();
          toast('홈 화면에 추가하는 중이에요! 잠시 뒤 아이콘을 확인해 주세요.');
        } else {
          prepareInstallModal();
          toast('설치를 취소했어요. ‘앱으로 설치하기’를 다시 누르면 돼요.');
        }
      }).catch(() => {});
    }
  }

  $('#installBtn').addEventListener('click', (e) => {
    e.preventDefault();
    if (isStandalone()) {
      toast('이미 앱처럼 열려 있어요. 홈 화면 아이콘으로 열면 더 빨라요.');
      return;
    }
    if (!isInAppBrowser() && window.__deferredInstall) { promptInstall(); return; }
    openModal();
    prepareInstallModal();
  });
  const installNowBtn = $('#installNow');
  if (installNowBtn) {
    installNowBtn.addEventListener('click', () => {
      if (window.__deferredInstall) { promptInstall(); return; }
      if (isInAppBrowser()) { openInBrowserForInstall(); return; }
      openModal();
    });
  }
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    window.__deferredInstall = e;
    prepareInstallModal();
  });
  window.addEventListener('appinstalled', () => {
    window.__deferredInstall = null;
    const btn = $('#installBtn');
    if (btn) btn.hidden = true;
    closeModal();
    toast('내포픽을 홈 화면에 추가했어요! 아이콘으로 바로 열 수 있어요.');
  });
  if (isStandalone()) {
    const btn = $('#installBtn');
    if (btn) btn.hidden = true;
  }
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('./sw.js', { scope: './', updateViaCache: 'none' }).catch(() => {});
    });
  }

  $('#favJump').addEventListener('click', () => {
    state.favOnly = true;
    go('life', { fav: true });
  });

  window.addEventListener('hashchange', applyHash);

  setInterval(() => {
    if (!DATA) return;
    const hero = $('.hero-date');
    if (hero) {
      const n = nowKST();
      hero.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>${n.dateText} · 지금 ${n.clock}`;
    }
    if (document.hidden) return;
    if (state.tab === 'life') refreshList();
    else if (state.tab === 'home') {
      const n = nowKST();
      const c = $('#openCount');
      if (c) c.innerHTML = `${openCountByCat(n).all}<small>곳</small>`;
    }
  }, 60000);

  load().then(() => {
    applyHash();
  }).catch((err) => {
    window.__NAEPO_ERRORS.push('load: ' + err.message);
    const view = $('#view');
    if (view) {
      view.innerHTML = `<div class="empty" style="margin-top:40px">
        <div class="e-emoji">📡</div>
        <h3>정보를 불러오지 못했어요</h3>
        <p>${esc(err.message)} — 잠시 후 새로고침해 주세요.</p>
        <button class="cta small" type="button" onclick="location.reload()">새로고침</button>
      </div>`;
    }
  });
})();
