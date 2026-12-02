import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { get, post, APIError } from "../api.js";
import { 灯点, 核证面板, 对拍面板, 错码条 } from "../释票UI.jsx";

// 接口占位页（05 占位释同票主入口）：
//   钉（可选补钉）→ 释写（新同票路径，回执自带核证）→ GET 核证释票
//   → 灯行同向对拍；错码条与核证面板永远同屏。
// 唯一权威 = 接口占位票行终态戳；忙灯/口态全部取自后端对拍的唯一派生。

export default function 接口占位() {
  const [rows, setRows] = useState([]);
  const [拍, set拍] = useState(null);
  const [证, set证] = useState(null);
  const [err, setErr] = useState(null);
  const [msg, setMsg] = useState("");
  const [忙票, set忙票] = useState("");
  const [对拍中, set对拍中] = useState(false);
  const 证区 = useRef(null);

  const loadAll = useCallback(async () => {
    const [rs, 拍r] = await Promise.all([
      get("/api/接口占位"),
      get("/api/占位释同票/对拍"),
    ]);
    setRows(rs);
    set拍(拍r);
  }, []);

  useEffect(() => {
    loadAll().catch((e) => setErr(e instanceof APIError ? e : new APIError(0, null, String(e))));
  }, [loadAll]);

  const 口灯 = useMemo(
    () => new Map((拍?.口对拍 || []).map((o) => [o.口号, o])),
    [拍],
  );
  const 票证 = useMemo(
    () => new Map((拍?.票对拍 || []).map((t) => [t.占位号, t])),
    [拍],
  );

  const 滚到证 = () => {
    requestAnimationFrame(() => 证区.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }));
  };

  const 刷新 = async () => {
    setErr(null);
    try {
      await loadAll();
      setMsg("已刷新占位行与灯行对拍。");
    } catch (e) {
      setErr(e instanceof APIError ? e : new APIError(0, null, String(e)));
    }
  };

  const 跑对拍 = async () => {
    setErr(null);
    set对拍中(true);
    try {
      const 拍r = await get("/api/占位释同票/对拍");
      const rs = await get("/api/接口占位");
      set拍(拍r);
      setRows(rs);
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
      滚到证();
    } catch (e) {
      const ae = e instanceof APIError ? e : new APIError(0, null, String(e));
      setErr(ae);
      if (ae.核证) set证(ae.核证);
    }
  };

  const 释票 = async (r) => {
    setErr(null);
    setMsg("");
    set忙票(r.占位号);
    try {
      // 释写走 05 新路径：同事务翻权威票 + 写同票释行 + 派生灯 + 事务内核证
      const body = await post(`/api/占位释同票/释/${encodeURIComponent(r.占位号)}`);
      set证(body.核证 || null);
      setMsg(`释写成功：${r.占位号} 已同票关闭，核证证真=${body.核证?.证真 ? "真" : "假"}。`);
      await loadAll();
      滚到证();
    } catch (e) {
      const ae = e instanceof APIError ? e : new APIError(0, null, String(e));
      setErr(ae);
      // 连点释/邻口串消等错码响应体里自带核证：错码与核证同屏
      if (ae.核证) set证(ae.核证);
      await loadAll().catch(() => {});
    } finally {
      set忙票("");
    }
  };

  const 钉口甲零口 = async () => {
    setErr(null);
    setMsg("");
    set忙票("钉-口甲-0");
    try {
      const 树 = await get("/api/枚举树");
      const root = 树
        .filter((n) => n.口号 === "口甲" && !n.父结点)
        .sort((a, b) => (a.入树时 < b.入树时 ? 1 : -1))[0];
      if (!root) throw new Error("口甲无枚举树根，无法钉票（先插棒）");
      const body = await post("/api/占位释同票/钉", { 结点号: root.结点号, 接口序: 0 });
      setMsg(`钉票成功：${body.占位号}（口态=${body.口态}，忙灯=${body.忙灯}）。`);
      await loadAll();
    } catch (e) {
      const ae = e instanceof APIError ? e : new APIError(0, null, String(e));
      setErr(ae);
      if (ae.核证) set证(ae.核证);
      await loadAll().catch(() => {});
    } finally {
      set忙票("");
    }
  };

  const 拉起收敛 = async () => {
    setErr(null);
    setMsg("");
    try {
      const rep = await post("/api/占位释同票/收敛");
      setMsg(
        `拉起收敛完成：处置 ${rep.处置数} 项（作废释行 ${rep.作废释行.length}、补证 ${rep.补证释行.length}、口态刷新 ${rep.口态刷新.length}），对拍全同向=${rep.对拍全同向 ? "是" : "否"}。`,
      );
      await loadAll();
    } catch (e) {
      setErr(e instanceof APIError ? e : new APIError(0, null, String(e)));
    }
  };

  return (
    <section>
      <h2 className="块题">接口占位 · 占位释同票</h2>
      <p className="说明">
        钉住接口后忙灯亮；点「释」必须在同一事务里关闭占位票（唯一权威）、写同票释行旁证、
        按权威派生忙灯，并当场核证。灯与流水指向不一致即报红；连点释只回
        <code> 释票-已结</code>，邻口释票不得串消本口占位。
      </p>

      <div className="行钮">
        <button className="次" type="button" onClick={刷新}>
          刷新
        </button>
        <button
          className="对拍钮"
          type="button"
          onClick={跑对拍}
          disabled={对拍中}
          title="重新拉取票级/口级同源对拍，灯与行必须同一方向"
        >
          {对拍中 ? "对拍中…" : "灯行同向对拍"}
        </button>
        <button className="次" type="button" onClick={钉口甲零口} disabled={忙票 === "钉-口甲-0"}>
          钉口甲·接口0
        </button>
        <button className="次" type="button" onClick={拉起收敛}>
          半截释拉起收敛
        </button>
      </div>

      {拍 ? (
        <p className="提示 对拍总览">
          灯行同向对拍总览：
          <span className={拍.全同向 ? "徽通" : "徽破"}>
            {拍.全同向 ? "全同向（灯行同一方向）" : "不全同向（必须切开核对）"}
          </span>
          {"　"}票级 <span className={拍.票全同向 ? "徽通" : "徽破"}>{拍.票全同向 ? "同向" : "破"}</span>
          {"　"}口账 <span className={拍.口全同向 ? "徽通" : "徽破"}>{拍.口全同向 ? "同向" : "破"}</span>
        </p>
      ) : null}

      {msg ? <p className="提示">{msg}</p> : null}

      {err ? (
        <div className="错码同屏">
          <错码条 err={err} />
          {err.核证 ? <核证面板 证={err.核证} 来源="错码同屏核证" /> : null}
        </div>
      ) : null}

      <div ref={证区}>
        {证 ? (
          <div className="证区外">
            <div className="证区操作">
              <span className="提示">核证切开（占位有无 / 流水释行 / 口态 / 核对点）</span>
              <button className="次 小钮" type="button" onClick={() => set证(null)}>
                收起核证
              </button>
            </div>
            <核证面板 证={证} />
          </div>
        ) : null}
      </div>

      <div className="表外">
        <table>
          <thead>
            <tr>
              <th>占位号（票）</th>
              <th>口号</th>
              <th>接口序</th>
              <th>票态（唯一权威）</th>
              <th>口忙灯（派生）</th>
              <th>钉时</th>
              <th>释时</th>
              <th>对拍核对</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={9}>暂无占位票（seed 应含口甲钉中一行；可点「钉口甲·接口0」）</td>
              </tr>
            ) : (
              rows.map((r) => {
                const 口 = 口灯.get(r.口号);
                const t = 票证.get(r.占位号);
                const 态 = r.态;
                const 健康 = t ? t.同向 && (态 === "钉" ? true : t.证真) : false;
                return (
                  <tr key={r.占位号} className={健康 ? "" : "行破"}>
                    <td><code>{r.占位号}</code></td>
                    <td>{r.口号}</td>
                    <td>{r.接口序}</td>
                    <td>
                      <span className={`票态徽 ${态 === "钉" ? "钉" : 态 === "释" ? "释" : ""}`}>
                        {态}
                      </span>
                    </td>
                    <td>
                      <灯点 向={口?.忙灯} />
                      <span className="灯文">{口?.忙灯 || "—"}</span>
                      <span className="灯副">（{口?.派生口态 || "未对拍"}）</span>
                    </td>
                    <td className="时格">{r.钉时}</td>
                    <td className="时格">{r.释时 || "—"}</td>
                    <td>
                      {t ? (
                        <span className={健康 ? "徽通" : "徽破"} title={t.结论}>
                          {态 === "钉"
                            ? t.同向
                              ? "钉中·灯账同向"
                              : "钉中·核证破"
                            : t.证真
                              ? "已释·核证真"
                              : "已释·核证破"}
                        </span>
                      ) : (
                        <span className="提示">未对拍</span>
                      )}
                    </td>
                    <td className="操作格">
                      <button
                        className="次 小钮"
                        type="button"
                        onClick={() => 查核证(r.占位号)}
                      >
                        核证
                      </button>
                      {态 === "钉" ? (
                        <button
                          type="button"
                          className="释钮"
                          disabled={忙票 === r.占位号}
                          onClick={() => 释票(r)}
                        >
                          {忙票 === r.占位号 ? "释中…" : "释"}
                        </button>
                      ) : null}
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
