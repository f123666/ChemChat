"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { FlaskConical, LogIn } from "lucide-react";
import { login, storeAuth } from "@/lib/api";

export function LoginForm() {
  const router = useRouter();
  const [username, setUsername] = useState("demo");
  const [password, setPassword] = useState("demo123456");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);

    try {
      const data = await login(username, password);
      storeAuth(data.access_token, data.user.username);
      router.push("/chat");
    } catch (err) {
      setError(err instanceof Error ? err.message : "登录失败");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-panel" aria-label="ChemChat login">
        <div className="brand" style={{ marginBottom: 24 }}>
          <span className="brand-mark">
            <FlaskConical size={19} />
          </span>
          <span>ChemChat</span>
        </div>
        <h1>化学分子式识别工作台</h1>
        <p>登录后上传结构图或化学题图，系统会保存每一次识别会话。</p>

        <form className="form-stack" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="username">账号</label>
            <input
              id="username"
              autoComplete="username"
              onChange={(event) => setUsername(event.target.value)}
              placeholder="demo"
              required
              value={username}
            />
          </div>
          <div className="field">
            <label htmlFor="password">密码</label>
            <input
              id="password"
              autoComplete="current-password"
              onChange={(event) => setPassword(event.target.value)}
              placeholder="demo123456"
              required
              type="password"
              value={password}
            />
          </div>
          {error ? <div className="error-text">{error}</div> : null}
          <button className="primary-button" disabled={isSubmitting} type="submit">
            <LogIn size={18} />
            {isSubmitting ? "登录中" : "登录"}
          </button>
        </form>

        <p className="auth-switch">
          还没有账号？<Link href="/register">立即注册</Link>
        </p>
      </section>
    </main>
  );
}
