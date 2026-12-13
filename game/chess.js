/* 中国象棋规则引擎（无依赖，可在浏览器或 Node 里跑） */
(function (root) {
  var FEN = 'rnbakabnr/9/1c5c1/p1p1p1p1p/9/9/P1P1P1P1P/1C5C1/9/RNBAKABNR';

  function parse(fen) {
    var rows = fen.split('/'), bd = [];
    for (var y = 0; y < 10; y++) {
      var s = rows[y] || '', row = [];
      for (var i = 0; i < s.length; i++) {
        var ch = s[i];
        if (ch >= '0' && ch <= '9') {
          for (var k = 0; k < +ch; k++) row.push(null);
        } else {
          row.push({ t: ch.toUpperCase(), c: ch === ch.toUpperCase() ? 'r' : 'b' });
        }
      }
      while (row.length < 9) row.push(null);
      bd.push(row.slice(0, 9));
    }
    return bd;
  }

  function clone(bd) {
    return bd.map(function (row) {
      return row.map(function (p) { return p ? { t: p.t, c: p.c } : null; });
    });
  }

  function at(bd, x, y) {
    if (x < 0 || x > 8 || y < 0 || y > 9) return undefined;
    return bd[y][x];
  }
  function inPalace(c, x, y) {
    if (x < 3 || x > 5) return false;
    return c === 'r' ? (y >= 7 && y <= 9) : (y >= 0 && y <= 2);
  }
  function ownHalf(c, y) {
    return c === 'r' ? y >= 5 : y <= 4;
  }

  function genPseudo(bd, x, y) {
    var p = at(bd, x, y);
    if (!p) return [];
    var c = p.c, out = [];
    function push(nx, ny) {
      if (nx < 0 || nx > 8 || ny < 0 || ny > 9) return false;
      var q = bd[ny][nx];
      if (q && q.c === c) return false;
      out.push([nx, ny]);
      return !q;
    }
    var i, nx, ny;

    if (p.t === 'K') {
      [[0, 1], [0, -1], [1, 0], [-1, 0]].forEach(function (d) {
        nx = x + d[0]; ny = y + d[1];
        if (inPalace(c, nx, ny)) push(nx, ny);
      });
    } else if (p.t === 'A') {
      [[1, 1], [1, -1], [-1, 1], [-1, -1]].forEach(function (d) {
        nx = x + d[0]; ny = y + d[1];
        if (inPalace(c, nx, ny)) push(nx, ny);
      });
    } else if (p.t === 'B') {
      [[2, 2], [2, -2], [-2, 2], [-2, -2]].forEach(function (d) {
        nx = x + d[0]; ny = y + d[1];
        if (nx < 0 || nx > 8 || ny < 0 || ny > 9) return;
        if (!ownHalf(c, ny)) return;
        if (at(bd, x + d[0] / 2, y + d[1] / 2)) return;
        push(nx, ny);
      });
    } else if (p.t === 'N') {
      [[1, 2, 0, 1], [-1, 2, 0, 1], [1, -2, 0, -1], [-1, -2, 0, -1],
       [2, 1, 1, 0], [2, -1, 1, 0], [-2, 1, -1, 0], [-2, -1, -1, 0]].forEach(function (m) {
        if (at(bd, x + m[2], y + m[3])) return;
        push(x + m[0], y + m[1]);
      });
    } else if (p.t === 'R') {
      [[0, 1], [0, -1], [1, 0], [-1, 0]].forEach(function (d) {
        nx = x + d[0]; ny = y + d[1];
        while (nx >= 0 && nx <= 8 && ny >= 0 && ny <= 9) {
          var q = bd[ny][nx];
          if (!q) { out.push([nx, ny]); }
          else { if (q.c !== c) out.push([nx, ny]); break; }
          nx += d[0]; ny += d[1];
        }
      });
    } else if (p.t === 'C') {
      [[0, 1], [0, -1], [1, 0], [-1, 0]].forEach(function (d) {
        nx = x + d[0]; ny = y + d[1];
        while (nx >= 0 && nx <= 8 && ny >= 0 && ny <= 9 && !bd[ny][nx]) {
          out.push([nx, ny]); nx += d[0]; ny += d[1];
        }
        nx += d[0]; ny += d[1];
        while (nx >= 0 && nx <= 8 && ny >= 0 && ny <= 9) {
          var q = bd[ny][nx];
          if (q) { if (q.c !== c) out.push([nx, ny]); break; }
          nx += d[0]; ny += d[1];
        }
      });
    } else if (p.t === 'P') {
      var fwd = c === 'r' ? -1 : 1;
      push(x, y + fwd);
      if (!ownHalf(c, y)) { push(x + 1, y); push(x - 1, y); }
    }
    return out;
  }

  function findKing(bd, c) {
    for (var y = 0; y < 10; y++) for (var x = 0; x < 9; x++) {
      var p = bd[y][x];
      if (p && p.t === 'K' && p.c === c) return [x, y];
    }
    return null;
  }

  function kingsFacing(bd) {
    var a = findKing(bd, 'r'), b = findKing(bd, 'b');
    if (!a || !b || a[0] !== b[0]) return false;
    var x = a[0], y1 = Math.min(a[1], b[1]), y2 = Math.max(a[1], b[1]);
    for (var y = y1 + 1; y < y2; y++) if (bd[y][x]) return false;
    return true;
  }

  /* 某方的将/帅是否被攻击（含将帅照面） */
  function inCheck(bd, c) {
    if (kingsFacing(bd)) return true;
    var k = findKing(bd, c);
    if (!k) return true;
    var enemy = c === 'r' ? 'b' : 'r';
    for (var y = 0; y < 10; y++) for (var x = 0; x < 9; x++) {
      var p = bd[y][x];
      if (!p || p.c !== enemy) continue;
      var mv = genPseudo(bd, x, y);
      for (var i = 0; i < mv.length; i++) {
        if (mv[i][0] === k[0] && mv[i][1] === k[1]) return true;
      }
    }
    return false;
  }

  function apply(bd, from, to) {
    var nb = clone(bd);
    var piece = nb[from[1]][from[0]];
    var cap = nb[to[1]][to[0]];
    nb[to[1]][to[0]] = piece;
    nb[from[1]][from[0]] = null;
    return { bd: nb, captured: cap };
  }

  function legalMoves(bd, x, y) {
    var p = at(bd, x, y);
    if (!p) return [];
    return genPseudo(bd, x, y).filter(function (m) {
      var nb = apply(bd, [x, y], m).bd;
      return !inCheck(nb, p.c);
    });
  }

  function allLegal(bd, c) {
    var list = [];
    for (var y = 0; y < 10; y++) for (var x = 0; x < 9; x++) {
      var p = bd[y][x];
      if (!p || p.c !== c) continue;
      var mv = legalMoves(bd, x, y);
      for (var i = 0; i < mv.length; i++) list.push({ from: [x, y], to: mv[i] });
    }
    return list;
  }

  var API = {
    FEN: FEN, parse: parse, clone: clone, at: at, genPseudo: genPseudo,
    inCheck: inCheck, kingsFacing: kingsFacing, apply: apply,
    legalMoves: legalMoves, allLegal: allLegal, findKing: findKing
  };
  if (typeof module === 'object' && module.exports) module.exports = API;
  root.XQ = API;
})(typeof globalThis !== 'undefined' ? globalThis : this);
