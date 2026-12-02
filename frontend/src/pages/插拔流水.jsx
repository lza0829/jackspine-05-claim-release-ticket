import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { get, post, APIError } from "../api.js";
import { 灯点, 核证面板, 对拍面板, 错码条 } from "../释票UI.jsx";

// 插拔流水页（05 同位页）：
//   * 每条流水按口号带出后端同源派生的忙灯方向（灯与释行必须同向）；
//   * 向='释' 且带关联票号的行是「同票释证」，高亮并可直接切开核证；
//   * 「灯行同向对拍」控件与接口占位页同名同后端、同一面板组件。
// 热拔口甲是底座历史动作（忙点热拔预期被拒落账），不是释票主线入口。

function 结果徽({ 结果 }) {
  if (结果 === "成") return <span className="徽通">{结果}</span>;
  if (结果 === "拒") return <span className="徽破">{结果}</span>;
  return <span className="徽废">{结果}</span>; // 半截作废 / 孤证作废
}

function 向徽({ 向 }) {
  if (向 === "释") return <span className="向徽 释">释</span>;
  if (向 === "拔") return <span className="向徽 拔">拔</span>;
  return <span className="向徽">{向}</span>;
}

export default function 插拔流水() {
  const [rows, setRows] = useState([]);
  const [拍, set拍] = useState(null);
  const [证, set证] = useState(null);
  const [err, setErr] = useState(null);
  const [msg, setMsg] = useState("");
  const [对拍中, set对拍中] = useState(false);
  const 证区 = useRef(null);

  const load = useCallback(async () => {
    const [rs, 拍r] = await Promise.all([
      get("/api/插拔流水"),
      get("/api/占位释同票/对拍"),
    ]);
    setRows(rs);
    set拍(拍r);
  }, []);

  useEffect(() => {
    load().catch((e) => setErr(e instanceof APIError ? e : new APIError(0, null, String(e))));
  }, [load]);

  const 口灯 = useMemo(
    () => new Map((拍?.口对拍 || []).map((o) => [o.口号, o])),
    [拍],
  );

  const 跑对拍 = async () => {
    setErr(null);
    set对拍中(true);
    try {
      const 拍r = await get("/api/占位释同票/对拍");
      set拍(拍r);
      setMsg(`灯行同向对拍完成：全同向=${拍r.全同向 ? "是" : "否"}。`);
    } catch (e) {
      setErr(e instanceof APIError ? e : new APIError(0, null, String(e)));
    } finally {
      set对拍中(false);
    }
  };

  const 查核证 = async (票号) => {
    setErr(null);
    try {
      const 证r = await get(`/api/占位释同票/核证/${encodeURIComponent(票号)}`);
      set证(证r);
      requestAnimationFrame(() => 证区.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }));
    } catch (e) {
      const ae = e instanceof APIError ? e : new APIError(0, null, String(e));
      setErr(ae);
      if (ae.核证) set证(ae.核证);
    }
  };

  const 热拔口甲 = async () => {
    setErr(null);
    try {
      await post("/api/拔", { 口号: "口甲" });
      setMsg("热拔口甲：已净拔（无钉中占位）。");
    } catch (e) {
      // 口甲带着 seed 钉票时，忙点热拔按底座语义被拒并落热拔账——预期内，
      // 但仍把错码显示出来，避免“只拨灯”式静默。
      const ae = e instanceof APIError ? e : new APIError(0, null, String(e));
      setErr(ae);
      setMsg("热拔口甲被拒（占位未释），已落热拔账；释票请走接口占位页「释」。");
    } finally {
      await load().catch(() => {});
    }
  };

  return (
    <section>
      <h2 className="块题">插拔流水</h2>
      <p className="说明">
        插/拔/释事件流水。释行用「关联票号」同票绑定接口占位权威票；
        每行口忙灯由后端按钉中权威数唯一派生，灯与释行必须指向同一方向。
      </p>

      <div className="行钮">
        <button className="次" type="button" onClick={() => load().then(() => setMsg("流水与对拍已刷新。")).catch((e) => setErr(e))}>
          刷新
        </button>
        <button className="对拍钮" type="button" onClick={跑对拍} disabled={对拍中}>
          {对拍中 ? "对拍中…" : "灯行同向对拍"}
        </button>
        <button className="次" type="button" onClick={热拔口甲}>
          热拔口甲
        </button>
      </div>

      {拍 ? (
        <p className="提示 对拍总览">
          灯行同向对拍总览：
          <span className={拍.全同向 ? "徽通" : "徽破"}>
            {拍.全同向 ? "全同向（灯与释行同一方向）" : "不全同向（释行/忙灯有分叉）"}
          </span>
        </p>
      ) : null}
      {msg ? <p className="提示">{msg}</p> : null}
      {err ? <错码条 err={err} /> : null}

      <div ref={证区}>
        {证 ? (
          <div className="证区外">
            <div className="证区操作">
              <span className="提示">流水释行切开核证</span>
              <button className="次 小钮" type="button" onClick={() => set证(null)}>
                收起核证
              </button>
            </div>
            <核证面板 证={证} />
          </div>
        ) : null}
      </div>

      <div className="表外">
        <table className="流水表">
          <thead>
            <tr>
              <th>记时</th>
              <th>口号</th>
              <th>向</th>
              <th>结果</th>
              <th>流水号</th>
              <th>关联票号（同票）</th>
              <th>口忙灯</th>
              <th>备注</th>
              <th>核证</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={9}>暂无流水行</td>
              </tr>
            ) : (
              rows.map((r, i) => {
                const 口 = 口灯.get(r.口号);
                const 是释行 = r.向 === "释";
                const 有效释 = 是释行 && r.结果 === "成" && !!r.关联票号;
                const 废释 = 是释行 && r.结果 !== "成";
                const 行类 = 有效释 ? "行释" : 废释 ? "行释废" : "";
                return (
                  <tr key={r.流水号 || i} className={行类}>
                    <td className="时格">{r.记时}</td>
                    <td>{r.口号}</td>
                    <td>{向徽({ 向: r.向 })}</td>
                    <td>{结果徽({ 结果: r.结果 })}</td>
                    <td><code>{r.流水号}</code></td>
                    <td>
                      {r.关联票号 ? <code className="票链">{r.关联票号}</code> : <span className="提示">—</span>}
                    </td>
                    <td>
                      <灯点 向={口?.忙灯} />
                      <span className="灯文">{口?.忙灯 || "—"}</span>
                    </td>
                    <td className="备注格">{r.备注 || ""}</td>
                    <td>
                      {有效释 ? (
                        <button className="次 小钮" type="button" onClick={() => 查核证(r.关联票号)}>
                          核证
                        </button>
                      ) : (
                        <span className="提示">—</span>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {拍 ? <对拍面板 拍={拍} /> : null}
    </section>
  );
}
