import React, { useEffect, useState } from "react";
import { get } from "../api.js";
import { 灯点 } from "../释票UI.jsx";

export default function 枚口核() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");

  async function load() {
    setErr("");
    try {
      setData(await get("/api/枚口核"));
    } catch (e) {
      setErr(String(e.message || e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  const rows = data?.行 || [];
  const cols = rows[0] ? Object.keys(rows[0]) : [];

  const 单元 = (c, r) => {
    const v = r[c];
    if (c === "核对") {
      return <span className={v === "过" ? "徽通" : "徽破"}>{v}</span>;
    }
    if (c === "忙灯") {
      return (
        <span className="灯格">
          <灯点 向={v} /> {String(v ?? "")}
        </span>
      );
    }
    if (c === "灯账同向") {
      return <span className={v === "是" ? "徽通" : "徽破"}>{v}</span>;
    }
    if (c === "全过") {
      return <span className={v ? "徽通" : "徽破"}>{v ? "是" : "否"}</span>;
    }
    return String(v ?? "");
  };

  return (
    <section>
      <h2 className="块题">枚口核</h2>
      <p className="说明">
        一口一核：口态、派生口态、忙灯、钉中、有效释行、灯账同向全部取自占位释同票唯一派生，
        四字段同源；存储灯向与权威派生不一致即判「破」。
      </p>
      <div className="行钮">
        <button className="次" type="button" onClick={load}>
          刷新
        </button>
        <button
          className="对拍钮"
          type="button"
          onClick={async () => {
            setErr("");
            try {
              const 拍 = await get("/api/占位释同票/对拍");
              window.alert(
                `灯行同向对拍：全同向=${拍.全同向 ? "是" : "否"}；票级=${拍.票全同向 ? "同向" : "破"}；口账=${拍.口全同向 ? "同向" : "破"}`,
              );
              await load();
            } catch (e) {
              setErr(String(e.message || e));
            }
          }}
        >
          灯行同向对拍
        </button>
      </div>
      {err ? <p className="提示 错">{err}</p> : null}
      {data ? (
        <p className="提示">
          全过：{" "}
          <span className={data.全过 ? "徽通" : "徽破"}>{data.全过 ? "是" : "否"}</span>
        </p>
      ) : null}
      <div className="表外">
        <table>
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i} className={r.核对 === "破" ? "行破" : ""}>
                {cols.map((c) => (
                  <td key={c}>{单元(c, r)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
