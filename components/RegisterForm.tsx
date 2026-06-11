"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { FlaskConical, UserPlus } from "lucide-react";
import { register, storeAuth } from "@/lib/api";

export function RegisterForm() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (password !== confirmPassword) {
      setError("两次输入的密码不一致");
      return;
    }

    setIsSubmitting(true);
    try {
      const data = await register({
        username: username.trim(),
        password,
        email: email.trim() || undefined,
      });
      storeAuth(data.access_token, data.user.username);
      router.push("/chat");
    } catch (err) {
      setError(err instanceof Error ? err.message : "注册失败");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-panel" aria-label="ChemChat register">
        <div className="brand" style={{ marginBottom: 24 }}>
          <span className="brand-mark">
            <FlaskConical size={19} />
          </span>
          <span>ChemChat</span>
        </div>
        <h1>创建 ChemChat 账号</h1>
        <p>注册后即可保存自己的化学识别会话、图片记录和模型回答日志。</p>

        <form className="form-stack" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="username">账号</label>
            <input
              id="username"
              autoComplete="username"
              minLength={3}
              maxLength={80}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="请输入 3-80 位账号"
              required
              value={username}
            />
          </div>
          <div className="field">
            <label htmlFor="email">邮箱，可选</label>
            <input
              id="email"
              autoComplete="email"
              onChange={(event) => setEmail(event.target.value)}
              placeholder="name@example.com"
              type="email"
              value={email}
            />
          </div>
          <div className="field">
            <label htmlFor="password">密码</label>
            <input
              id="password"
              autoComplete="new-password"
              minLength={6}
              maxLength={72}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="至少 6 位"
              required
              type="password"
              value={password}
            />
          </div>
          <div className="field">
            <label htmlFor="confirm-password">确认密码</label>
            <input
              id="confirm-password"
              autoComplete="new-password"
              minLength={6}
              maxLength={72}
              onChange={(event) => setConfirmPassword(event.target.value)}
              placeholder="再次输入密码"
              required
              type="password"
              value={confirmPassword}
            />
          </div>
          {error ? <div className="error-text">{error}</div> : null}
          <button className="primary-button" disabled={isSubmitting} type="submit">
            <UserPlus size={18} />
            {isSubmitting ? "注册中" : "注册并进入"}
          </button>
        </form>

        <p className="auth-switch">
          已有账号？<Link href="/login">返回登录</Link>
        </p>
      </section>
    </main>
  );
}
