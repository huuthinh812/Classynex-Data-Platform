import { startPreferences } from './preferences.js';

const $ = (id) => document.getElementById(id);

/* ================= i18n ================= */
const I18N = {
  vi: {
    locale: 'vi-VN',
    refreshAria: 'Chu kỳ làm mới', refresh5s: 'Mỗi 5 giây', refresh15s: 'Mỗi 15 giây', refresh1m: 'Mỗi phút', paused: 'Tạm dừng',
    liveOk: (s) => `Cập nhật · ${s}`, liveErr: 'Mất kết nối ClickHouse', liveWait: 'Đang kết nối…',
    agoS: (n) => `${n} giây trước`, agoM: (n) => `${n} phút trước`, agoH: (n) => `${n} giờ trước`, justNow: 'vừa xong',
    lead: "Theo dõi hoạt động học tập và doanh thu trên dữ liệu LMS mô phỏng.",
    askPlaceholder: "Ví dụ: Doanh thu tuần này?", askAria: 'Câu hỏi về dữ liệu',
    askButton: "Gửi câu hỏi",
    askDisabled: "Hỏi AI cần được cấu hình trên máy chủ.",
    recentQ: 'Câu hỏi gần đây',
    pipeTitle: "Trạng thái pipeline",
    nAirflow: 'Sinh học viên mỗi 10 giây', nPostgres: 'Nguồn OLTP', nDebezium: 'Đọc WAL (CDC)', nKafka: 'Luồng sự kiện', nClickhouse: 'Kho phân tích',
    sLag: 'Độ trễ đầu-cuối', sRate: 'Sự kiện / phút', sTotal: 'Sự kiện đã nạp',
    pipeNote: 'Đo tại ClickHouse, điểm cuối của pipeline: thời gian từ bản ghi mới nhất đến bây giờ.',
    pipeLive: 'Đang chảy', pipeSlow: 'Chậm', pipeStopped: 'Ngừng', pipeEmpty: 'Chưa có dữ liệu', pipeErr: 'Không đọc được',
    clear: 'Xóa hội thoại',
    stScope: 'Kiểm tra phạm vi', stRetrieve: (n) => `Ngữ cảnh RAG · ${n} ví dụ`, stLlm: (m) => `${m} viết SQL`, stGuard: 'Kiểm tra an toàn',
    stQuery: 'ClickHouse', stThinking: 'AI đang viết SQL…',
    tabChart: 'Biểu đồ', tabTable: 'Bảng', tabSql: 'SQL',
    copy: 'Chép SQL', copied: 'Đã chép SQL', csv: 'Tải CSV', retry: 'Hỏi lại',
    rows: (n) => `${n} dòng`, totalTime: (s) => `${s} giây`, retried: (n) => `tự sửa lỗi sau ${n} lần thử`,
    context: 'Ngữ cảnh đã dùng', you: 'B',
    noRows: 'Truy vấn chạy được nhưng không có dòng nào khớp.',
    oosTitle: 'Ngoài phạm vi dữ liệu',
    oosBody: 'Câu hỏi này nằm ngoài phạm vi dữ liệu LMS nên tôi không biết câu trả lời.',
    oosHint: 'Hãy hỏi về học viên, khóa học, doanh thu, thanh toán, bài thi hoặc chứng chỉ. Không có truy vấn nào được chạy.',
    errTitle: 'Không trả lời được', err429: 'Hỏi nhanh quá, đợi một phút rồi thử lại.', lastSql: 'SQL cuối cùng',
    kRevenue: 'Doanh thu ghi nhận', kStudents: 'Học viên', kEnrollments: 'Lượt đăng ký', kPassRate: 'Tỷ lệ thi đạt', kCerts: 'Chứng chỉ đã cấp',
    vsPrev: '30 phút gần nhất so với 30 phút trước đó', lastHour: (n) => `+${n} trong 1 giờ`, acrossCourses: (n) => `trên ${n} khóa học`,
    examsOf: (a, b) => `${a}/${b} bài thi đạt`, lessons: (n) => `${n} bài học hoàn thành`, lastHalfHour: '30 phút gần nhất',
    lineTitle: 'Học viên mới mỗi phút', lineDesc: 'Theo giờ trình duyệt của bạn',
    windowAria: 'Khoảng thời gian', win30: '30 phút', win60: '60 phút', win180: '3 giờ', win720: '12 giờ',
    asTable: 'Xem dạng bảng', noNewStudents: 'Chưa có học viên mới trong khoảng này',
    newStudents: (n) => `${n} học viên mới`, colMinute: 'Phút', colNewStudents: 'Học viên mới',
    revCatTitle: 'Doanh thu theo danh mục', revCatDesc: 'Tổng tiền thanh toán, USD',
    revTip: (a, n) => `${a} từ ${n} giao dịch`,
    topTitle: 'Khóa học được đăng ký nhiều nhất', topDesc: 'Top 10 theo lượt đăng ký', enrollTip: (n) => `${n} lượt đăng ký`,
    payTitle: 'Phương thức thanh toán', payDesc: 'Tỷ lệ số giao dịch',
    payTip: (n, p, a) => `${n} giao dịch (${p}%) · ${a}`,
    colMethod: 'Phương thức', colTx: 'Giao dịch', colShare: 'Tỷ lệ', colAmount: 'Số tiền', colAvg: 'Trung bình',
    passTitle: 'Tỷ lệ thi đạt theo danh mục', passDesc: 'Phần trăm bài thi đạt điểm yêu cầu',
    passTip: (p, n) => `${p}% đạt trên ${n} bài thi`,
    recentTitle: "Đăng ký mới nhất",
    noEnrollments: 'Chưa có lượt đăng ký', colTime: 'Thời gian', colStudent: 'Học viên', colCourse: 'Khóa học', colPrice: 'Học phí',
    noData: 'Chưa có dữ liệu',
    footNote: 'Dữ liệu mô phỏng bằng Faker cho mục đích demo.',
    pay: { credit_card: 'Thẻ tín dụng', paypal: 'PayPal', bank_transfer: 'Chuyển khoản' },
    level: { beginner: 'cơ bản', intermediate: 'trung cấp', advanced: 'nâng cao' },
    title: "Tổng quan học tập",
    askIntro: "Đặt câu hỏi về học viên, khóa học hoặc doanh thu.",
    suggestions: "Câu hỏi gợi ý",
    analytics: "Phân tích chi tiết",
    queryDetails: "Chi tiết truy vấn",
    convTitle: "Kết quả hỏi AI",
  },
  en: {
    locale: 'en-US',
    refreshAria: 'Refresh interval', refresh5s: 'Every 5s', refresh15s: 'Every 15s', refresh1m: 'Every minute', paused: 'Paused',
    liveOk: (s) => `Updated · ${s}`, liveErr: 'ClickHouse unreachable', liveWait: 'Connecting…',
    agoS: (n) => `${n}s ago`, agoM: (n) => `${n}m ago`, agoH: (n) => `${n}h ago`, justNow: 'just now',
    lead: "Track learning activity and revenue with simulated LMS data.",
    askPlaceholder: "e.g. Revenue this week?", askAria: 'Question about the data',
    askButton: "Send question",
    askDisabled: "Ask AI requires server configuration.",
    recentQ: 'Recent questions',
    pipeTitle: "Pipeline status",
    nAirflow: 'New student every 10s', nPostgres: 'OLTP source', nDebezium: 'Reads the WAL (CDC)', nKafka: 'Event stream', nClickhouse: 'Analytics store',
    sLag: 'End-to-end lag', sRate: 'Events / min', sTotal: 'Events loaded',
    pipeNote: 'Measured in ClickHouse, the end of the pipeline: time from the newest record to now.',
    pipeLive: 'Flowing', pipeSlow: 'Slow', pipeStopped: 'Stopped', pipeEmpty: 'No data yet', pipeErr: 'Unreachable',
    clear: 'Clear conversation',
    stScope: 'Scope check', stRetrieve: (n) => `RAG context · ${n} examples`, stLlm: (m) => `${m} wrote SQL`, stGuard: 'Safety check',
    stQuery: 'ClickHouse', stThinking: 'The AI is writing SQL…',
    tabChart: 'Chart', tabTable: 'Table', tabSql: 'SQL',
    copy: 'Copy SQL', copied: 'SQL copied', csv: 'Download CSV', retry: 'Ask again',
    rows: (n) => `${n} rows`, totalTime: (s) => `${s}s`, retried: (n) => `self-corrected after ${n} attempts`,
    context: 'Context used', you: 'Y',
    noRows: 'The query ran but no rows matched.',
    oosTitle: 'Out of scope',
    oosBody: 'This question is outside the scope of the LMS data, so I don’t know the answer.',
    oosHint: 'Ask about students, courses, revenue, payments, exams or certificates. No query was run.',
    errTitle: 'Could not answer', err429: 'Too many questions, wait a minute and try again.', lastSql: 'Last SQL',
    kRevenue: 'Recorded revenue', kStudents: 'Students', kEnrollments: 'Enrollments', kPassRate: 'Exam pass rate', kCerts: 'Certificates issued',
    vsPrev: 'last 30 min vs the 30 min before', lastHour: (n) => `+${n} in the last hour`, acrossCourses: (n) => `across ${n} courses`,
    examsOf: (a, b) => `${a}/${b} exams passed`, lessons: (n) => `${n} lessons completed`, lastHalfHour: 'Last 30 min',
    lineTitle: 'New students per minute', lineDesc: 'In your browser’s time zone',
    windowAria: 'Time range', win30: '30 min', win60: '60 min', win180: '3 hours', win720: '12 hours',
    asTable: 'Show as table', noNewStudents: 'No new students in this range',
    newStudents: (n) => `${n} new students`, colMinute: 'Minute', colNewStudents: 'New students',
    revCatTitle: 'Revenue by category', revCatDesc: 'Total payments, USD',
    revTip: (a, n) => `${a} from ${n} payments`,
    topTitle: 'Most enrolled courses', topDesc: 'Top 10 by enrollments', enrollTip: (n) => `${n} enrollments`,
    payTitle: 'Payment methods', payDesc: 'Share of transactions',
    payTip: (n, p, a) => `${n} transactions (${p}%) · ${a}`,
    colMethod: 'Method', colTx: 'Transactions', colShare: 'Share', colAmount: 'Amount', colAvg: 'Average',
    passTitle: 'Exam pass rate by category', passDesc: 'Percent of exams that met the passing score',
    passTip: (p, n) => `${p}% passed out of ${n} exams`,
    recentTitle: "Latest enrollments",
    noEnrollments: 'No enrollments yet', colTime: 'Time', colStudent: 'Student', colCourse: 'Course', colPrice: 'Price',
    noData: 'No data yet',
    footNote: 'Synthetic data generated with Faker for demo purposes.',
    pay: { credit_card: 'Credit card', paypal: 'PayPal', bank_transfer: 'Bank transfer' },
    level: { beginner: 'beginner', intermediate: 'intermediate', advanced: 'advanced' },
    title: "Learning overview",
    askIntro: "Ask about learners, courses or revenue.",
    suggestions: "Suggested questions",
    analytics: "Detailed breakdowns",
    queryDetails: "Query details",
    convTitle: "AI answers",
  },
};
let lang = 'vi';
let T = I18N[lang];
let nf = new Intl.NumberFormat(T.locale);
const compact = (n) => new Intl.NumberFormat(T.locale, { notation: 'compact', maximumFractionDigits: 1 }).format(n);
const fmtNum = (n) => (n == null || isNaN(n) ? '–' : Math.abs(n) >= 100000 ? compact(n) : nf.format(n));
const fmtMoney = (n) => (n == null || isNaN(n) ? '–' : '$' + fmtNum(n));
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// ClickHouse DateTime is UTC without an offset; mark it as UTC so the browser shows local time.
const toDate = (s) => {
  s = String(s);
  if (/[zZ]|[+-]\d\d:?\d\d$/.test(s)) return new Date(s);
  return new Date(s.length === 10 ? s + 'T00:00:00Z' : s.replace(' ', 'T') + 'Z');
};
const hhmm = (d) => d.toLocaleTimeString(T.locale, { hour: '2-digit', minute: '2-digit' });
const ago = (sec) => sec < 5 ? T.justNow : sec < 60 ? T.agoS(Math.round(sec)) : sec < 3600 ? T.agoM(Math.round(sec / 60)) : T.agoH(Math.round(sec / 3600));

const ICON = {
  check: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>',
  x: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M18 6L6 18M6 6l12 12"/></svg>',
  clock: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  info: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>',
  warn: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9.5 17h-19z"/><path d="M12 10v4M12 17h.01"/></svg>',
  copy: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>',
  down: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 4v12M6 10l6 6 6-6M4 20h16"/></svg>',
  redo: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5"/></svg>',
  hist: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5M12 7v5l3 2"/></svg>',
  ai: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/></svg>',
};

/* ================= helpers ================= */
const tip = $('tooltip');
function showTip(evt, title, value) {
  tip.innerHTML = `<div class="t">${esc(title)}</div><div class="v">${esc(value)}</div>`;
  tip.style.display = 'block';
  const pad = 14, w = tip.offsetWidth, h = tip.offsetHeight;
  let x = evt.clientX + pad, y = evt.clientY + pad;
  if (x + w > innerWidth - 8) x = evt.clientX - w - pad;
  if (y + h > innerHeight - 8) y = evt.clientY - h - pad;
  tip.style.left = x + 'px'; tip.style.top = y + 'px';
}
const hideTip = () => { tip.style.display = 'none'; };
let toastTimer;
function toast(msg) {
  const el = $('toast'); el.textContent = msg; el.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 1800);
}
async function getJSON(path) {
  const r = await fetch(path, { cache: 'no-store' });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}
function niceStep(raw) {
  const p = Math.pow(10, Math.floor(Math.log10(Math.max(raw, 1))));
  const f = raw / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
}
const AVA = ['#257de0', '#f47230', '#00b894', '#7c5cff', '#e0457b', '#0ea5b7'];
const initials = (name) => String(name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join('').toUpperCase();
const avaColor = (name) => AVA[[...String(name)].reduce((s, c) => s + c.charCodeAt(0), 0) % AVA.length];

/* ================= charts ================= */
function drawLine(box, pts, tipValue, ariaLabel) {
  const W = box.clientWidth, H = box.clientHeight;
  if (!W || !pts.length) return;
  const m = { t: 12, r: 16, b: 26, l: 48 };
  const iw = W - m.l - m.r, ih = H - m.t - m.b;
  const t0 = pts[0].t.getTime(), t1 = pts[pts.length - 1].t.getTime() || t0 + 1;
  const vmaxRaw = Math.max(...pts.map((p) => p.v), 1);
  const step = niceStep(vmaxRaw / 4);
  const vmax = Math.ceil(vmaxRaw / step) * step;
  const x = (t) => m.l + (t1 === t0 ? iw / 2 : (iw * (t - t0)) / (t1 - t0));
  const y = (v) => m.t + ih - (ih * v) / vmax;
  let g = '';
  for (let v = 0; v <= vmax; v += step) {
    g += `<line x1="${m.l}" x2="${W - m.r}" y1="${y(v)}" y2="${y(v)}" stroke="${v === 0 ? 'var(--axis)' : 'var(--grid)'}" shape-rendering="crispEdges"/>`;
    g += `<text class="tick" x="${m.l - 8}" y="${y(v) + 4}" text-anchor="end">${fmtNum(v)}</text>`;
  }
  const spanDays = (t1 - t0) > 36 * 3600e3;
  const tickFmt = (d) => spanDays ? d.toLocaleDateString(T.locale, { day: '2-digit', month: '2-digit' }) : hhmm(d);
  const nTicks = Math.max(2, Math.min(7, Math.floor(iw / 90)));
  for (let i = 0; i < nTicks; i++) {
    const t = t0 + ((t1 - t0) * i) / (nTicks - 1);
    g += `<text class="tick" x="${x(t)}" y="${H - 6}" text-anchor="${i === 0 ? 'start' : i === nTicks - 1 ? 'end' : 'middle'}">${tickFmt(new Date(t))}</text>`;
  }
  const path = pts.map((p, i) => `${i ? 'L' : 'M'}${x(p.t.getTime()).toFixed(1)},${y(p.v).toFixed(1)}`).join('');
  const area = `${path}L${x(t1)},${y(0)}L${x(t0)},${y(0)}Z`;
  const lastPt = pts[pts.length - 1];
  const gid = 'lg-' + box.id;
  box.innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(ariaLabel)}">
      <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--series-1)" stop-opacity=".22"/><stop offset="1" stop-color="var(--series-1)" stop-opacity="0"/></linearGradient></defs>
      ${g}
      <path d="${area}" fill="url(#${gid})"/>
      <path d="${path}" fill="none" stroke="var(--series-1)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
      <circle cx="${x(lastPt.t.getTime())}" cy="${y(lastPt.v)}" r="4" fill="var(--series-1)" stroke="var(--surface)" stroke-width="2"/>
      <g class="xh" style="display:none">
        <line class="xh-l" y1="${m.t}" y2="${m.t + ih}" stroke="var(--axis)"/>
        <circle class="xh-c" r="4.5" fill="var(--series-1)" stroke="var(--surface)" stroke-width="2"/>
      </g>
      <rect class="hit" x="${m.l}" y="${m.t}" width="${iw}" height="${ih}" fill="transparent"/>
    </svg>`;
  const svg = box.querySelector('svg'), xh = svg.querySelector('.xh'), hit = svg.querySelector('.hit');
  hit.addEventListener('mousemove', (e) => {
    const r = svg.getBoundingClientRect();
    const mx = ((e.clientX - r.left) / r.width) * W;
    let best = pts[0], bd = Infinity;
    for (const p of pts) { const dd = Math.abs(x(p.t.getTime()) - mx); if (dd < bd) { bd = dd; best = p; } }
    const px = x(best.t.getTime());
    xh.style.display = '';
    xh.querySelector('.xh-l').setAttribute('x1', px); xh.querySelector('.xh-l').setAttribute('x2', px);
    xh.querySelector('.xh-c').setAttribute('cx', px); xh.querySelector('.xh-c').setAttribute('cy', y(best.v));
    showTip(e, spanDays ? best.t.toLocaleString(T.locale) : hhmm(best.t), tipValue(best.v));
  });
  hit.addEventListener('mouseleave', () => { xh.style.display = 'none'; hideTip(); });
}

function drawSpark(svg, values, label) {
  const W = 300, H = 40;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  if (!values.length) { svg.innerHTML = ''; return; }
  const max = Math.max(...values, 1);
  const x = (i) => (values.length === 1 ? W / 2 : (W * i) / (values.length - 1));
  const y = (v) => H - 3 - ((H - 8) * v) / max;
  const d = values.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
  svg.innerHTML = `<title>${esc(label)}</title>
    <path d="${d}L${W},${H}L0,${H}Z" fill="var(--wash)"/>
    <path d="${d}" fill="none" stroke="var(--series-1)" stroke-width="1.6" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>`;
}

function renderHBars(el, data, { name, value, fmt = fmtNum, max, tipTitle, tipValue }) {
  if (!el) return;
  if (!data.length) { el.innerHTML = `<div class="empty" style="grid-column:1/-1">${esc(T.noData)}</div>`; return; }
  const top = max ?? Math.max(...data.map(value), 1);
  el.innerHTML = data.map((d, i) => {
    const pct = Math.max(0, Math.min(100, (100 * value(d)) / top)).toFixed(2);
    return `<div class="name" title="${esc(tipTitle(d))}">${name(d)}</div>
      <div class="lane" data-i="${i}"><div class="track">
        <div class="bar" style="width:${pct}%"></div>
        <span class="val" style="left:${pct}%">${esc(fmt(value(d)))}</span>
      </div></div>`;
  }).join('');
  el.querySelectorAll('.lane').forEach((lane) => {
    const d = data[+lane.dataset.i];
    lane.addEventListener('mousemove', (e) => showTip(e, tipTitle(d), tipValue(d)));
    lane.addEventListener('mouseleave', hideTip);
  });
}

const PAY_ORDER = ['credit_card', 'paypal', 'bank_transfer'];
const PAY_SLOT = { credit_card: '--series-1', paypal: '--series-2', bank_transfer: '--series-3' };
function renderPayments(data) {
  const byKey = Object.fromEntries(data.map((d) => [d.method, d]));
  const parts = PAY_ORDER.map((k) => ({ key: k, ...(byKey[k] || { payments: 0, amount: 0 }) }));
  const total = parts.reduce((s, p) => s + p.payments, 0);
  const seg = $('pay-seg'), legend = $('pay-legend');
  if (!total) { seg.innerHTML = ''; legend.innerHTML = `<span>${esc(T.noData)}</span>`; $('pay-table').innerHTML = ''; return; }
  seg.setAttribute('aria-label', parts.map((p) => `${T.pay[p.key]} ${Math.round(100 * p.payments / total)}%`).join(', '));
  seg.innerHTML = parts.filter((p) => p.payments > 0).map((p) => {
    const pct = 100 * p.payments / total;
    return `<div class="part" data-k="${p.key}" style="flex:${p.payments} 1 0;background:var(${PAY_SLOT[p.key]})">${pct >= 9 ? Math.round(pct) + '%' : ''}</div>`;
  }).join('');
  seg.querySelectorAll('.part').forEach((el) => {
    const p = parts.find((x) => x.key === el.dataset.k);
    el.addEventListener('mousemove', (e) => showTip(e, T.pay[p.key], T.payTip(nf.format(p.payments), (100 * p.payments / total).toFixed(1), nf.format(p.amount))));
    el.addEventListener('mouseleave', hideTip);
  });
  legend.innerHTML = parts.map((p) => `<span class="key"><span class="sw" style="background:var(${PAY_SLOT[p.key]})"></span>${T.pay[p.key]} <b>${nf.format(p.payments)}</b></span>`).join('');
  $('pay-table').innerHTML = `<table>
    <thead><tr><th>${T.colMethod}</th><th class="r">${T.colTx}</th><th class="r">${T.colShare}</th><th class="r">${T.colAmount}</th><th class="r">${T.colAvg}</th></tr></thead>
    <tbody>${parts.map((p) => `<tr><td>${T.pay[p.key]}</td><td class="r">${nf.format(p.payments)}</td>
      <td class="r">${(100 * p.payments / total).toFixed(1)}%</td><td class="r">$${nf.format(p.amount)}</td>
      <td class="r">${p.payments ? '$' + nf.format(Math.round(p.amount / p.payments)) : '–'}</td></tr>`).join('')}</tbody></table>`;
}

/* ================= overview ================= */
let last = null, lastTrends = [], lastPipe = null, lastOk = null, lastErr = false;
const seenEnroll = new Set();
let firstFeed = true;

function delta(cur, prev) {
  if (!prev && !cur) return `<span class="delta flat" title="${esc(T.vsPrev)}">→ 0%</span>`;
  if (!prev) return `<span class="delta up" title="${esc(T.vsPrev)}">↑ ${nf.format(cur)}</span>`;
  const p = Math.round((100 * (cur - prev)) / prev);
  const cls = p > 0 ? 'up' : p < 0 ? 'down' : 'flat';
  return `<span class="delta ${cls}" title="${esc(T.vsPrev)}">${p > 0 ? '↑' : p < 0 ? '↓' : '→'} ${Math.abs(p)}%</span>`;
}
function halves(key) {
  const v = lastTrends.map((r) => +r[key] || 0);
  const cur = v.slice(-30).reduce((a, b) => a + b, 0), prev = v.slice(-60, -30).reduce((a, b) => a + b, 0);
  return [cur, prev, v];
}

function renderKpi(k) {
  const [rc, rp, rv] = halves('revenue'), [sc, sp, sv] = halves('students'), [ec, ep, ev] = halves('enrollments');
  $('k-revenue').textContent = fmtMoney(k.revenue);
  $('k-revenue-sub').innerHTML = `${delta(rc, rp)}<span>${esc(T.lastHalfHour)}</span>`;
  drawSpark($('sp-revenue'), rv, T.kRevenue);
  $('k-students').textContent = fmtNum(k.students);
  $('k-students-sub').innerHTML = `${delta(sc, sp)}<span>${esc(T.lastHour(nf.format(k.students_last_hour)))}</span>`;
  drawSpark($('sp-students'), sv, T.kStudents);
  $('k-enrollments').textContent = fmtNum(k.enrollments);
  $('k-enrollments-sub').innerHTML = `${delta(ec, ep)}<span>${esc(T.acrossCourses(nf.format(k.courses)))}</span>`;
  drawSpark($('sp-enrollments'), ev, T.kEnrollments);
  $('k-passrate').textContent = k.exams_taken ? (100 * k.exams_passed / k.exams_taken).toFixed(1) + '%' : '–';
  $('k-exams').textContent = T.examsOf(nf.format(k.exams_passed), nf.format(k.exams_taken));
  $('k-certs').textContent = fmtNum(k.certificates);
  $('k-lessons').textContent = T.lessons(nf.format(k.lessons_done));
}

let lineData = [];
function renderLine() {
  const box = $('line');
  if (!last) {
    box.innerHTML = `<div class="empty">${esc(lastErr ? T.liveErr : T.liveWait)}</div>`;
    return;
  }
  const pts = lineData.map((d) => ({ t: toDate(d.minute), v: +d.students }));
  if (!pts.length) { box.innerHTML = `<div class="empty">${esc(T.noNewStudents)}</div>`; $('line-table').innerHTML = ''; return; }
  drawLine(box, pts, (v) => T.newStudents(nf.format(v)), T.lineTitle);
  $('line-table').innerHTML = `<table><thead><tr><th>${T.colMinute}</th><th class="r">${T.colNewStudents}</th></tr></thead><tbody>${
    pts.filter((p) => p.v > 0).slice(-30).reverse().map((p) => `<tr><td>${hhmm(p.t)}</td><td class="r">${nf.format(p.v)}</td></tr>`).join('')
  }</tbody></table>`;
}

function renderRecent(data) {
  if (!data.length) { $('recent').innerHTML = `<div class="empty">${esc(T.noEnrollments)}</div>`; return; }
  const keyOf = (d) => `${d.enrolled_at}|${d.student}|${d.course}`;
  $('recent').innerHTML = `<table class="feed">
    <thead><tr><th>${T.colStudent}</th><th>${T.colCourse}</th><th>${T.colTime}</th><th class="r">${T.colPrice}</th></tr></thead>
    <tbody>${data.map((d) => {
      const isNew = !firstFeed && !seenEnroll.has(keyOf(d));
      return `<tr class="${isNew ? 'new' : ''}">
        <td><div class="who"><span class="ava" style="background:${avaColor(d.student)}">${esc(initials(d.student))}</span>${esc(d.student)}</div></td>
        <td>${esc(d.course)}</td>
        <td style="color:var(--text-3)">${toDate(d.enrolled_at).toLocaleTimeString(T.locale)}</td>
        <td class="r">$${nf.format(d.price)}</td></tr>`;
    }).join('')}</tbody></table>`;
  data.forEach((d) => seenEnroll.add(keyOf(d)));
  firstFeed = false;
}

function renderPipe() {
  const badge = $('pipe-badge'), flow = $('flow');
  const nodes = flow.querySelectorAll('.node');
  if (!lastPipe) {
    badge.className = lastOk || lastErr ? 'badge bad' : 'badge';
    badge.textContent = lastOk || lastErr ? T.pipeErr : T.liveWait;
    flow.classList.add('idle'); nodes.forEach((n) => n.classList.remove('active'));
    return;
  }
  const lag = lastPipe.lag_seconds;
  let state = 'good', label = T.pipeLive;
  if (lag == null) { state = ''; label = T.pipeEmpty; }
  else if (lag > 600) { state = 'bad'; label = T.pipeStopped; }
  else if (lag > 90) { state = 'warn'; label = T.pipeSlow; }
  badge.className = `badge ${state}`;
  badge.innerHTML = `${state === 'good' ? '<span class="bdot"></span>' : ''}${esc(label)}`;
  flow.classList.toggle('idle', state !== 'good');
  nodes.forEach((n) => n.classList.toggle('active', state === 'good' || state === 'warn'));
  $('s-lag').textContent = lag == null ? '–' : lag < 60 ? `${Math.max(0, Math.round(lag))}s` : lag < 3600 ? `${Math.round(lag / 60)}m` : `${Math.round(lag / 3600)}h`;
  $('s-rate').textContent = nf.format(lastPipe.events_per_min);
  $('s-total').textContent = fmtNum(lastPipe.events_total);
}

function renderLive() {
  const el = $('live');
  if (lastErr) { el.className = 'live err'; $('live-text').textContent = T.liveErr; }
  else if (lastOk) { el.className = 'live ok'; $('live-text').textContent = T.liveOk(ago((Date.now() - lastOk) / 1000)); }
  else { el.className = 'live'; $('live-text').textContent = T.liveWait; }
}

function renderAll() {
  renderPipe();
  if (!last) { renderLine(); return; }
  const { kpi, line, rev, top, pay, pass, recent } = last;
  renderKpi(kpi);
  lineData = line; renderLine();
  renderHBars($('rev-cat'), rev, {
    name: (d) => esc(d.category), value: (d) => +d.revenue, fmt: (v) => '$' + fmtNum(v),
    tipTitle: (d) => d.category, tipValue: (d) => T.revTip(nf.format(d.revenue), nf.format(d.payments)),
  });
  renderHBars($('top-courses'), top, {
    name: (d) => `${esc(d.course)}<small>${esc(T.level[d.level] || d.level)}</small>`, value: (d) => +d.enrollments,
    tipTitle: (d) => d.course, tipValue: (d) => T.enrollTip(nf.format(d.enrollments)),
  });
  renderPayments(pay);
  renderHBars($('pass-cat'), pass, {
    name: (d) => esc(d.category), value: (d) => +d.pass_rate, max: 100, fmt: (v) => v.toFixed(1) + '%',
    tipTitle: (d) => d.category, tipValue: (d) => T.passTip((+d.pass_rate).toFixed(1), nf.format(d.submissions)),
  });
  renderRecent(recent);
}

async function refresh() {
  const win = $('window').value;
  try {
    const [kpi, trends, line, rev, top, pay, pass, recent] = await Promise.all([
      getJSON('/api/kpi'), getJSON('/api/trends?minutes=60'), getJSON(`/api/students_timeline?minutes=${win}`),
      getJSON('/api/revenue_by_category'), getJSON('/api/top_courses?limit=10'), getJSON('/api/payment_methods'),
      getJSON('/api/pass_rate_by_category'), getJSON('/api/recent_enrollments?limit=10'),
    ]);
    lastTrends = trends;
    try { lastPipe = await getJSON('/api/pipeline'); } catch { lastPipe = null; }
    last = { kpi, line, rev, top, pay, pass, recent };
    lastErr = false; lastOk = Date.now();
    renderAll();
  } catch (err) {
    lastErr = true; console.error(err);
    if (!last) renderAll();
  }
  renderLive();
}

/* ================= ask AI ================= */
let askReady = false, askModel = '';
let turns = [];
let turnSeq = 0;
const HIST_KEY = 'classynex-ask-history';
const getHistory = () => { try { return JSON.parse(localStorage.getItem(HIST_KEY) || '[]'); } catch { return []; } };
const pushHistory = (q) => localStorage.setItem(HIST_KEY, JSON.stringify([q, ...getHistory().filter((x) => x !== q)].slice(0, 8)));

async function initAsk() {
  try {
    const h = await getJSON('/api/health');
    askReady = !!h.ask_enabled; askModel = h.ask_model || '';
  } catch { askReady = false; }
  $('ask-off').hidden = askReady;
  $('ask-btn').disabled = !askReady;
  $('ask-input').disabled = !askReady;
  if (askReady) loadChips();
  renderThread();
  const preset = new URLSearchParams(location.search).get('ask');
  if (preset && askReady) { $('ask-input').value = preset.slice(0, 300); submitAsk(); }
}

async function loadChips() {
  try {
    const requestLang = lang;
    const list = await getJSON(`/api/ask/templates?lang=${requestLang}`);
    if (requestLang !== lang) return;
    const want = ['revenue_this_week_by_category', 'top_courses_revenue', 'lowest_pass_rate_courses', 'new_students_per_hour', 'revenue_until_date', 'latest_certificates'];
    const pick = want.map((id) => list.find((t) => t.id === id)).filter(Boolean);
    const shown = (pick.length >= 4 ? pick : list).slice(0, 6);
    $('ask-chips').innerHTML = shown.map((t) => `<button type="button" class="chip">${esc(t.question)}</button>`).join('');
    $('ask-suggestions').hidden = !shown.length;
    $('ask-chips').querySelectorAll('.chip').forEach((b) => b.addEventListener('click', () => ask(b.textContent)));
  } catch { /* Suggestions are optional. */ }
}

function ask(q) { $('ask-input').value = q; submitAsk(); }

async function submitAsk(evt) {
  if (evt) evt.preventDefault();
  const q = $('ask-input').value.trim();
  if (q.length < 2 || !askReady) return;
  closeRecent();
  pushHistory(q);
  const turn = { id: ++turnSeq, q, state: 'loading', tab: 'chart' };
  turns.push(turn);
  $('ask-input').value = '';
  renderThread();
  document.getElementById(`turn-${turn.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  try {
    const r = await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: q, lang }) });
    const body = await r.json().catch(() => ({}));
    if (r.ok) {
      turn.data = body;
      turn.state = body.status === 'out_of_scope' ? 'oos' : 'ok';
      turn.tab = body.chart === 'table' ? 'table' : 'chart';
    } else {
      const d = body.detail;
      turn.state = 'error';
      turn.error = r.status === 429 ? T.err429 : typeof d === 'string' ? d : (d && d.error) || `HTTP ${r.status}`;
      turn.sql = d && d.sql; turn.trace = d && d.trace;
    }
  } catch (err) {
    turn.state = 'error'; turn.error = String(err);
  }
  renderTurn(turn);
}

const isNum = (v) => typeof v === 'number' || (typeof v === 'string' && v.trim() !== '' && !isNaN(+v));
const looksTime = (v) => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}/.test(v);
const moneyCol = (c) => /revenue|amount|price|income|sales|doanh|tien|fee/i.test(c);
const fmtCell = (v, col = '') => typeof v === 'number' ? (moneyCol(col) ? fmtMoney(v) : fmtNum(v))
  : looksTime(v) && v.length > 10 ? toDate(v).toLocaleString(T.locale) : v;

function chartKind(d) {
  const rows = d.rows, cols = d.columns;
  if (!rows.length) return 'empty';
  let c = d.chart;
  if (c === 'number' && !(rows.length === 1 && rows[0].some(isNum))) c = 'table';
  if ((c === 'bar' || c === 'line') && !(cols.length >= 2 && rows.every((r) => isNum(r[1])))) c = 'table';
  if (c === 'line' && !rows.every((r) => looksTime(String(r[0])))) c = 'bar';
  return c;
}

function highlightSql(sql) {
  // Tokenise first so keyword colouring never touches string literals.
  const KW = new Set(['SELECT', 'FROM', 'WHERE', 'GROUP', 'ORDER', 'BY', 'LIMIT', 'WITH', 'AS', 'JOIN', 'LEFT', 'INNER', 'ON', 'AND', 'OR', 'NOT', 'IN', 'DESC', 'ASC', 'HAVING', 'UNION', 'ALL', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'INTERVAL', 'DISTINCT', 'IS', 'NULL', 'FILL', 'STEP', 'TO', 'HOUR', 'MINUTE', 'DAY', 'WEEK', 'MONTH']);
  return String(sql).split(/('(?:[^'\\]|\\.)*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b)/).map((tok, i, arr) => {
    if (!tok) return '';
    if (tok[0] === "'") return `<span class="str">${esc(tok)}</span>`;
    if (/^\d/.test(tok)) return `<span class="n">${esc(tok)}</span>`;
    if (/^[A-Za-z_]/.test(tok)) {
      if (KW.has(tok.toUpperCase())) return `<span class="kw">${esc(tok)}</span>`;
      if (/^\s*\(/.test(arr[i + 1] || '')) return `<span class="fn">${esc(tok)}</span>`;
    }
    return esc(tok);
  }).join('');
}

function tableHtml(cols, rows) {
  return `<div class="scroll"><table>
    <thead><tr>${cols.map((c, i) => `<th class="${rows.length && isNum(rows[0][i]) ? 'r' : ''}">${esc(c)}</th>`).join('')}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${r.map((v, i) => `<td class="${isNum(v) ? 'r' : ''}">${esc(fmtCell(v, cols[i]))}</td>`).join('')}</tr>`).join('')}</tbody>
  </table></div>`;
}

const fmtMs = (ms) => ms < 1000 ? `${ms}ms` : `${(ms / 1000).toFixed(1)}s`;
function stepsHtml(trace, loading) {
  const items = (trace || []).map((s) => {
    const label = s.step === 'scope' ? T.stScope
      : s.step === 'retrieve' ? T.stRetrieve((s.examples || []).length)
      : s.step === 'llm' ? T.stLlm(s.model || askModel) + (s.attempt > 1 ? ` #${s.attempt}` : '')
      : s.step === 'guard' ? T.stGuard
      : `${T.stQuery}${s.rows != null ? ' · ' + T.rows(nf.format(s.rows)) : ''}`;
    return `<span class="step ${s.ok ? 'ok' : 'fail'}" title="${esc(s.error || '')}">${s.ok ? ICON.check : ICON.x}${esc(label)}<span class="t">${fmtMs(s.ms)}</span></span>`;
  });
  if (loading) items.push(`<span class="step run"><span class="spin"></span>${esc(T.stThinking)}</span>`);
  return items.length ? `<div class="steps">${items.join('')}</div>` : '';
}

function turnHtml(t) {
  const canExport = t.state === 'ok' && t.data.sql;
  const head = `<div class="turn-head">
      <div class="avatar">${esc(T.you)}</div>
      <div class="q">${esc(t.q)}</div>
      <div class="turn-tools">
        ${canExport ? `<button class="ghost" data-act="copy" title="${esc(T.copy)}" aria-label="${esc(T.copy)}">${ICON.copy}</button>
        <button class="ghost" data-act="csv" title="${esc(T.csv)}" aria-label="${esc(T.csv)}">${ICON.down}</button>` : ''}
        ${t.state !== 'loading' ? `<button class="ghost" data-act="retry" title="${esc(T.retry)}" aria-label="${esc(T.retry)}">${ICON.redo}</button>` : ''}
      </div>
    </div>`;
  let body = '';
  if (t.state === 'loading') {
    body = `${stepsHtml([], true)}<div class="skel" style="width:72%"></div><div class="skel" style="width:48%"></div><div class="skel" style="width:100%;height:110px;border-radius:12px"></div>`;
  } else if (t.state === 'oos') {
    body = `${stepsHtml(t.data.trace)}<div class="notice">${ICON.info}<div><b>${esc(T.oosTitle)}</b><p>${esc(T.oosBody)}</p><p style="margin-top:4px;font-size:13px">${esc(T.oosHint)}</p></div></div>`;
  } else if (t.state === 'error') {
    body = `${stepsHtml(t.trace)}<div class="notice err">${ICON.warn}<div><b>${esc(T.errTitle)}</b><p>${esc(t.error)}</p></div></div>
      ${t.sql ? `<div style="margin-top:12px"><div class="meta" style="margin:0 0 6px">${esc(T.lastSql)}</div><pre class="sql">${highlightSql(t.sql)}</pre></div>` : ''}`;
  } else {
    const d = t.data, kind = chartKind(d);
    let chartPane;
    if (kind === 'empty') chartPane = `<div class="empty">${esc(T.noRows)}</div>`;
    else if (kind === 'number') chartPane = `<div class="big-answer">${d.columns.map((c, i) => isNum(d.rows[0][i])
        ? `<div><div class="l">${esc(c)}</div><div class="v num">${esc(fmtCell(+d.rows[0][i], c))}</div></div>` : '').join('')}</div>`;
    else if (kind === 'bar') chartPane = `<div class="hbars" id="t${t.id}-bars"></div>`;
    else if (kind === 'line') chartPane = `<div class="line-box" id="t${t.id}-line"></div>`;
    else chartPane = tableHtml(d.columns, d.rows);
    const tabs = kind === 'table' || kind === 'empty' ? ['table', 'sql'] : ['chart', 'table', 'sql'];
    if (!tabs.includes(t.tab)) t.tab = tabs[0];
    const pane = t.tab === 'sql' ? `<pre class="sql">${highlightSql(d.sql)}</pre>`
      : t.tab === 'table' ? (d.rows.length ? tableHtml(d.columns, d.rows) : `<div class="empty">${esc(T.noRows)}</div>`)
      : chartPane;
    const retrieve = (d.trace || []).find((s) => s.step === 'retrieve');
    body = `<p class="expl">${esc(d.explanation)}</p>
      <div class="tabs" role="tablist">${tabs.map((k) => `<button role="tab" data-tab="${k}" aria-selected="${t.tab === k}">${esc(k === 'chart' ? T.tabChart : k === 'table' ? T.tabTable : T.tabSql)}</button>`).join('')}</div>
      <div class="pane">${pane}</div>
      <details class="query-details"><summary>${esc(T.queryDetails)}</summary>
      ${stepsHtml(d.trace)}
      <div class="meta">
        <span>${ICON.clock}${esc(T.totalTime(((d.total_ms || 0) / 1000).toFixed(1)))}</span>
        <span>${esc(T.rows(nf.format(d.rows.length)))}</span>
        <span>${ICON.ai}${esc(d.model || askModel)}</span>
        ${d.attempts > 1 ? `<span>${esc(T.retried(d.attempts))}</span>` : ''}
        ${retrieve && retrieve.examples?.length ? `<details><summary>${esc(T.context)}</summary><ul>${retrieve.examples.map((e) => `<li>${esc(e)}</li>`).join('')}</ul></details>` : ''}
      </div>
      </details>
      ${(d.follow_ups || []).length ? `<div class="follow">${d.follow_ups.map((f) => `<button class="chip" data-follow>${esc(f)}</button>`).join('')}</div>` : ''}`;
  }
  return `${head}<div class="answer">${body}</div>`;
}

function wireTurn(t) {
  const el = document.getElementById(`turn-${t.id}`);
  if (!el) return;
  el.querySelectorAll('[data-tab]').forEach((b) => b.addEventListener('click', () => { t.tab = b.dataset.tab; renderTurn(t); }));
  el.querySelectorAll('[data-follow]').forEach((b) => b.addEventListener('click', () => ask(b.textContent)));
  el.querySelector('[data-act="retry"]')?.addEventListener('click', () => ask(t.q));
  el.querySelector('[data-act="copy"]')?.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(t.data.sql); toast(T.copied); } catch {}
  });
  el.querySelector('[data-act="csv"]')?.addEventListener('click', () => {
    const q = (v) => /[",\n]/.test(String(v ?? '')) ? `"${String(v).replace(/"/g, '""')}"` : String(v ?? '');
    const csv = [t.data.columns.map(q).join(','), ...t.data.rows.map((r) => r.map(q).join(','))].join('\n');
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv' })), download: 'classynex-answer.csv' });
    a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  });
  if (t.state === 'ok' && t.tab === 'chart') {
    const d = t.data, kind = chartKind(d);
    if (kind === 'bar') {
      const money = moneyCol(d.columns[1] || '');
      renderHBars(document.getElementById(`t${t.id}-bars`), d.rows.slice(0, 30), {
        name: (r) => esc(fmtCell(r[0])), value: (r) => +r[1], fmt: (v) => money ? fmtMoney(v) : fmtNum(v),
        tipTitle: (r) => String(fmtCell(r[0])), tipValue: (r) => `${d.columns[1]}: ${money ? fmtMoney(+r[1]) : nf.format(+r[1])}`,
      });
    } else if (kind === 'line') {
      const pts = d.rows.map((r) => ({ t: toDate(String(r[0])), v: +r[1] }));
      drawLine(document.getElementById(`t${t.id}-line`), pts, (v) => `${d.columns[1]}: ${nf.format(v)}`, t.q);
    }
  }
}

function renderTurn(t) {
  const el = document.getElementById(`turn-${t.id}`);
  if (!el) return renderThread();
  el.innerHTML = turnHtml(t);
  wireTurn(t);
}

function renderThread() {
  const th = $('thread');
  $('conversation').hidden = !turns.length;
  th.innerHTML = turns.map((t) => `<article class="card turn" id="turn-${t.id}"></article>`).join('');
  turns.forEach((t) => { document.getElementById(`turn-${t.id}`).innerHTML = turnHtml(t); wireTurn(t); });
}

/* recent-questions popover */
let recentIdx = -1;
function openRecent() {
  const list = getHistory();
  const pop = $('recent-pop');
  if (!list.length || !askReady || $('ask-input').value.trim()) { closeRecent(); return; }
  pop.innerHTML = `<div class="h">${esc(T.recentQ)}</div>` + list.map((q, i) => `<button type="button" data-i="${i}" class="${i === recentIdx ? 'active' : ''}">${ICON.hist}<span>${esc(q)}</span></button>`).join('');
  pop.hidden = false;
  pop.querySelectorAll('button').forEach((b) => b.addEventListener('mousedown', (e) => { e.preventDefault(); ask(list[+b.dataset.i]); }));
}
function closeRecent() { $('recent-pop').hidden = true; recentIdx = -1; }

/* ================= language & theme ================= */
function applyLang(next) {
  lang = next; T = I18N[lang]; nf = new Intl.NumberFormat(T.locale);
  document.title = `${T.title} · Classynex`;
  document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = T[el.dataset.i18n]; });
  document.querySelectorAll('[data-i18n-aria]').forEach((el) => el.setAttribute('aria-label', T[el.dataset.i18nAria]));
  document.querySelectorAll('[data-i18n-ph]').forEach((el) => el.setAttribute('placeholder', T[el.dataset.i18nPh]));
  renderLive();
  renderAll();
  renderThread();
  if (askReady) loadChips();
}

/* ================= wiring ================= */
$('ask-form').addEventListener('submit', submitAsk);
$('ask-input').addEventListener('focus', openRecent);
$('ask-input').addEventListener('input', openRecent);
$('ask-input').addEventListener('blur', () => setTimeout(closeRecent, 120));
$('ask-input').addEventListener('keydown', (e) => {
  const list = getHistory();
  if ($('recent-pop').hidden || !list.length) return;
  if (e.key === 'ArrowDown') { e.preventDefault(); recentIdx = (recentIdx + 1) % list.length; openRecent(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); recentIdx = (recentIdx - 1 + list.length) % list.length; openRecent(); }
  else if (e.key === 'Enter' && recentIdx >= 0) { e.preventDefault(); ask(list[recentIdx]); }
  else if (e.key === 'Escape') closeRecent();
});
document.addEventListener('keydown', (e) => {
  const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || '');
  if ((e.key === '/' && !typing) || (e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey))) {
    e.preventDefault(); $('ask-input').focus(); $('ask-input').scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
});
$('clear-thread').addEventListener('click', () => { turns = []; renderThread(); $('ask-input').focus(); });
function openLinkedDisclosure() {
  const target = $(location.hash.slice(1));
  if (target instanceof HTMLDetailsElement) target.open = true;
}
addEventListener('hashchange', openLinkedDisclosure);
openLinkedDisclosure();
let timer = null;
function schedule() { clearInterval(timer); const ms = +$('refresh').value; if (ms > 0) timer = setInterval(refresh, ms); }
$('refresh').addEventListener('change', schedule);
$('window').addEventListener('change', refresh);
setInterval(renderLive, 1000);
let rz;
addEventListener('resize', () => {
  clearTimeout(rz);
  rz = setTimeout(() => { renderLine(); turns.forEach((t) => { if (t.state === 'ok' && t.tab === 'chart') renderTurn(t); }); }, 150);
});

startPreferences(applyLang);
initAsk();
refresh();
schedule();
