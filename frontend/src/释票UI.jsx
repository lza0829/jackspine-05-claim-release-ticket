// 05 占位释同票 —— 前端共用件：忙灯灯点、四源核证面板、灯行同向对拍面板、错码条。
// 所有灯向/口态都直接渲染后端「占位释同票」唯一派生算法的结果，
// 前端不做任何本地加减拨灯。

import React from "react";

export function 灯点({ 向, 标题 }) {
  const 亮 = 向 === "亮";
  return (
    <span
      className={`灯点 ${亮 ? "灯亮" : "灯灭"}`}
      title={标题 || `忙灯：${向 || "未知"}`}
      aria-label={`忙灯${向 || "未知"}`}
    >
      <span className="灯芯" />
    </span>
  );
}

export function 状态徽({ 过, 真, children }) {
  // 通用红绿徽：过/真 为 true 走通色，否则破色。
  const 好 = 过 === undefined ? !!真 : !!过;
  return <span className={好 ? "徽通" : "徽破"}>{children}</span>;
}

function 字段行({ k, v, 强 }) {
  if (v === undefined || v === null || v === "") return null;
  return (
    <div className="证字段">
      <span className="证字段名">{k}</span>
      <span className={`证字段值 ${强 || ""}`}>{v}</span>
    </div>
  );
}

// 核证面板：严格按 GET /api/占位释同票/核证/{票} 的四组键切开渲染。
export function 核证面板({ 证, 来源 }) {
  if (!证) return null;
  const 占 = 证.占位有无 || {};
  const 流 = 证.流水释行 || {};
  const 口 = 证.口态;
  const 点 = Array.isArray(证.核对点) ? 证.核对点 : [];
  return (
    <section className="证卡" aria-label="核证释票">
      <header className="证头">
        <div className="证头左">
          <h3 className="证题">核证释票</h3>
          <code className="证票号">{证.占位号 || "—"}</code>
          {证.错码 ? <span className="错码牌 证内错码">错码 {证.错码}</span> : null}
          {来源 ? <span className="证来源">{来源}</span> : null}
        </div>
        <div className="证头右">
          <span className={证.证真 ? "徽通 大徽" : "徽破 大徽"}>
            {证.证真 ? "证真 · 空闲可核" : "证破 · 核不过"}
          </span>
          <span className={证.同向 ? "徽通" : "徽破"}>
            灯行同向：{证.同向 ? "是" : "否"}
          </span>
        </div>
      </header>
      <p className={`证结论 ${证.证真 ? "通" : "破"}`}>结论：{证.结论 || "—"}</p>

      <div className="证组grid">
        <div className="证组">
          <h4 className="证组题">占位有无</h4>
          <字段行 k="占位行" v={占.有 ? "存在" : "不存在"} />
          <字段行
            k="权威终态"
            v={占.态 ? <span className={`票态徽 ${占.态 === "钉" ? "钉" : "释"}`}>{占.态}</span> : "—"}
          />
          <字段行 k="口号" v={证.口号} />
          <字段行 k="结点号" v={占.结点号} />
          <字段行 k="接口序" v={占.接口序} />
          <字段行 k="钉时" v={占.钉时} />
          <字段行 k="释时" v={占.释时} />
        </div>

        <div className="证组">
          <h4 className="证组题">流水释行</h4>
          <字段行 k="有效同票释行" v={`${流.有效条数 ?? 0} 条`} 强={流.有效条数 === 1 ? "通字" : "破字"} />
          <字段行 k="全部释行" v={`${流.全部条数 ?? 流.条数 ?? 0} 条`} />
          <字段行 k="流水号" v={流.流水号} />
          <字段行 k="记时" v={流.记时} />
          <字段行 k="关联票号" v={流.关联票号} />
          {!(流.有效条数 > 0) ? <p className="证空">无有效同票释行（抽证/缺证）</p> : null}
        </div>

        <div className="证组">
          <h4 className="证组题">口态</h4>
          {口 ? (
            <>
              <字段行 k="存储口态" v={口.存储} />
              <字段行 k="派生口态" v={口.派生} />
              <div className="证字段">
                <span className="证字段名">忙灯（派生）</span>
                <span className="证字段值">
                  <灯点 向={口.忙灯} /> {口.忙灯}
                </span>
              </div>
              <字段行 k="存储灯向" v={口.存储灯向} />
              <字段行 k="钉中数" v={口.钉中} />
              <字段行 k="枚举树根" v={口.树根} />
              <字段行
                k="灯账同源"
                v={口.存储灯向 === 口.忙灯 ? "是" : "否"}
                强={口.存储灯向 === 口.忙灯 ? "通字" : "破字"}
              />
            </>
          ) : (
            <p className="证空">票不存在，无口态可核</p>
          )}
        </div>

        <div className="证组 证组宽">
          <h4 className="证组题">核对点</h4>
          <ul className="核点列">
            {点.map((p, i) => (
              <li key={`${p.核对点}-${i}`} className={p.过 ? "核点 过" : "核点 破"}>
                <span className="核点标">{p.过 ? "✓" : "✗"}</span>
                <span className="核点名">{p.核对点}</span>
                <span className="核点期望">期望：{p.期望}</span>
                <span className="核点实际">实际：{p.实际}</span>
              </li>
            ))}
            {点.length === 0 ? <li className="证空">无核对点</li> : null}
          </ul>
        </div>
      </div>
    </section>
  );
}

// 灯行同向对拍面板：接口占位页与插拔流水页共用，保证两页同一种说法。
export function 对拍面板({ 拍 }) {
  if (!拍) return null;
  const 口 = 拍.口对拍 || [];
  const 票 = 拍.票对拍 || [];
  const 孤 = 拍.孤释行 || [];
  return (
    <section className="对拍板" aria-label="灯行同向对拍">
      <header className="对拍头">
        <h3 className="证题">灯行同向对拍</h3>
        <span className={拍.全同向 ? "徽通 大徽" : "徽破 大徽"}>
          全同向：{拍.全同向 ? "是（灯与行同一方向）" : "否（双真相/断证）"}
        </span>
        <span className={拍.票全同向 ? "徽通" : "徽破"}>票级 {拍.票全同向 ? "同向" : "破"}</span>
        <span className={拍.口全同向 ? "徽通" : "徽破"}>口账 {拍.口全同向 ? "同向" : "破"}</span>
      </header>

      <h4 className="对拍小节题">口态 × 忙灯 × 释行（同源派生）</h4>
      <div className="表外 内表">
        <table>
          <thead>
            <tr>
              <th>口号</th>
              <th>存储口态</th>
              <th>派生口态</th>
              <th>忙灯</th>
              <th>存储灯向</th>
              <th>灯账同向</th>
              <th>钉中</th>
              <th>树根</th>
              <th>有效释行</th>
            </tr>
          </thead>
          <tbody>
            {口.map((o) => (
              <tr key={o.口号} className={o.灯账同向 ? "" : "行破"}>
                <td>{o.口号}</td>
                <td>{o.存储口态}</td>
                <td>{o.派生口态}</td>
                <td>
                  <灯点 向={o.忙灯} /> {o.忙灯}
                </td>
                <td>{o.存储灯向}</td>
                <td>
                  <span className={o.灯账同向 ? "徽通" : "徽破"}>
                    {o.灯账同向 ? "是" : "否"}
                  </span>
                </td>
                <td>{o.钉中}</td>
                <td>{o.树根}</td>
                <td>{o.释行总数}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h4 className="对拍小节题">票级对拍（权威票 × 同票释行 × 灯）</h4>
      <div className="表外 内表">
        <table>
          <thead>
            <tr>
              <th>占位号（票）</th>
              <th>口号</th>
              <th>权威态</th>
              <th>有效释行</th>
              <th>口忙灯</th>
              <th>同向</th>
              <th>证真</th>
              <th>结论</th>
            </tr>
          </thead>
          <tbody>
            {票.map((t) => {
              const 态 = t.占位有无?.态 || "?";
              const 灯 = t.口态?.忙灯 || "?";
              const 有效 = t.流水释行?.有效条数 ?? 0;
              const 健康 = t.同向 && (态 === "钉" ? true : t.证真);
              return (
                <tr key={t.占位号} className={健康 ? "" : "行破"}>
                  <td><code>{t.占位号}</code></td>
                  <td>{t.口号}</td>
                  <td>
                    <span className={`票态徽 ${态 === "钉" ? "钉" : 态 === "释" ? "释" : ""}`}>{态}</span>
                  </td>
                  <td className={有效 === 1 || (态 === "钉" && 有效 === 0) ? "通字" : "破字"}>{有效}</td>
                  <td><灯点 向={灯} /> {灯}</td>
                  <td><span className={t.同向 ? "徽通" : "徽破"}>{t.同向 ? "是" : "否"}</span></td>
                  <td><span className={t.证真 ? "徽通" : "徽破"}>{t.证真 ? "真" : "假/钉中"}</span></td>
                  <td className="结论文">{t.结论}</td>
                </tr>
              );
            })}
            {票.length === 0 ? (
              <tr><td colSpan={8}>暂无占位票</td></tr>
            ) : null}
          </tbody>
        </table>
      </div>

      {孤.length > 0 ? (
        <div className="孤证条">
          <strong>孤释行（关联不到票，已被对拍截出）：</strong>
          {孤.map((g) => (
            <span key={g.流水号} className="孤证 chip">
              {g.流水号} · {g.口号} · {g.结果}
            </span>
          ))}
        </div>
      ) : null}
    </section>
  );
}

// 错码条：错码占位释票与消息；核证由调用方紧贴同屏渲染。
export function 错码条({ err }) {
  if (!err) return null;
  const 码 = err.错码 || (err.status ? `HTTP-${err.status}` : "请求失败");
  return (
    <div className="错码条" role="alert">
      <span className="错码牌">错码 {码}</span>
      <span className="错码文">{err.message || String(err)}</span>
    </div>
  );
}
