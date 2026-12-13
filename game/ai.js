/* 象棋电脑对手：迭代加深 + 阿尔法贝塔 + 吃子优先排序 + 时间上限
   依赖 chess.js 提供的 XQ（genPseudo / inCheck / allLegal） */
(function (root) {
  var XQ = root.XQ || (typeof require === 'function' ? require('./chess.js') : null);

  var VAL = { K: 6000, R: 900, C: 450, N: 400, A: 200, B: 200, P: 100 };
  /* 兵越靠前越值钱；马炮居中略加分 */
  function posBonus(p, x, y) {
    if (p.t === 'P') {
      if (p.c === 'r') return (6 - y) * 12 + (x >= 3 && x <= 5 ? 8 : 0);
      return (y - 3) * 12 + (x >= 3 && x <= 5 ? 8 : 0);
    }
    if (p.t === 'N' || p.t === 'C') return (4 - Math.abs(x - 4)) * 4;
    return 0;
  }

  function evaluate(bd, color) {
    var s = 0;
    for (var y = 0; y < 10; y++) for (var x = 0; x < 9; x++) {
      var p = bd[y][x];
      if (!p) continue;
      var v = VAL[p.t] + posBonus(p, x, y);
      s += p.c === color ? v : -v;
    }
    return s;
  }

  function other(c) { return c === 'r' ? 'b' : 'r'; }

  /* 就地走子/撤销，避免整盘克隆 */
  function make(bd, f, t) {
    var piece = bd[f[1]][f[0]];
    var cap = bd[t[1]][t[0]];
    bd[t[1]][t[0]] = piece;
    bd[f[1]][f[0]] = null;
    return cap;
  }
  function unmake(bd, f, t, cap) {
    bd[f[1]][f[0]] = bd[t[1]][t[0]];
    bd[t[1]][t[0]] = cap || null;
  }

  function legal(bd, x, y) {
    var p = bd[y][x];
    if (!p) return [];
    var ps = XQ.genPseudo(bd, x, y), out = [];
    for (var i = 0; i < ps.length; i++) {
      var m = ps[i], cap = make(bd, [x, y], m);
      if (!XQ.inCheck(bd, p.c)) out.push(m);
      unmake(bd, [x, y], m, cap);
    }
    return out;
  }

  function allMoves(bd, c) {
    var list = [];
    for (var y = 0; y < 10; y++) for (var x = 0; x < 9; x++) {
      var p = bd[y][x];
      if (!p || p.c !== c) continue;
      var mv = legal(bd, x, y);
      for (var i = 0; i < mv.length; i++) list.push({ f: [x, y], t: mv[i] });
    }
    return list;
  }

  function scoreMove(bd, m) {
    var v = 0, cap = bd[m.t[1]][m.t[0]];
    if (cap) v += VAL[cap.t] * 10;
    if (bd[m.f[1]][m.f[0]] && bd[m.f[1]][m.f[0]].t === 'P') v += 5;
    return v;
  }

  var deadline = 0, timedOut = false;

  function search(bd, color, depth, alpha, beta) {
    if (Date.now() > deadline) { timedOut = true; return evaluate(bd, color); }
    var moves = allMoves(bd, color);
    if (!moves.length) return -99999 + (10 - depth); /* 无路可走＝输 */
    if (depth <= 0) return evaluate(bd, color);

    moves.sort(function (a, b) { return scoreMove(bd, b) - scoreMove(bd, a); });

    var best = -1e9;
    for (var i = 0; i < moves.length; i++) {
      var m = moves[i], cap = make(bd, m.f, m.t);
      var s = -search(bd, other(color), depth - 1, -beta, -alpha);
      unmake(bd, m.f, m.t, cap);
      if (timedOut) return best === -1e9 ? s : best;
      if (s > best) best = s;
      if (best > alpha) alpha = best;
      if (alpha >= beta) break;
    }
    return best;
  }

  /* 返回 {f,t}，没有可走的返回 null */
  function bestMove(bd, color, maxDepth, msLimit) {
    var moves = allMoves(bd, color);
    if (!moves.length) return null;
    moves.sort(function (a, b) { return scoreMove(bd, b) - scoreMove(bd, a); });

    deadline = Date.now() + (msLimit || 1200);
    timedOut = false;
    maxDepth = maxDepth || 3;

    var best = moves[0], reached = 0;
    for (var d = 1; d <= maxDepth; d++) {
      var alpha = -1e9, localBest = null, localScore = -1e9;
      for (var i = 0; i < moves.length; i++) {
        var m = moves[i], cap = make(bd, m.f, m.t);
        var s = -search(bd, other(color), d - 1, -1e9, -alpha);
        unmake(bd, m.f, m.t, cap);
        if (timedOut) break;
        if (s > localScore) { localScore = s; localBest = m; }
        if (s > alpha) alpha = s;
      }
      if (localBest) { best = localBest; reached = d; }
      if (timedOut) break;
    }
    return { f: best.f, t: best.t, depth: reached };
  }

  var API = { bestMove: bestMove, evaluate: evaluate, allMoves: allMoves };
  if (typeof module === 'object' && module.exports) module.exports = API;
  root.XQAI = API;
})(typeof globalThis !== 'undefined' ? globalThis : this);
