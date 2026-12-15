import { createContext, useContext, useState } from "react";
import { api, session } from "./api.js";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => session.get()?.user || null);

  function adopt(res) {
    session.set({ token: res.token, user: res.user });
    setUser(res.user);
    return res.user;
  }

  const value = {
    user,
    isOfficer: user && user.role !== "citizen",
    async login(email, password) {
      return adopt(await api("/auth/login", { method: "POST", body: { email, password }, auth: false }));
    },
    async googleLogin(credential) {
  return adopt(
    await api("/auth/google", {
      method: "POST",
      body: { credential },
      auth: false,
    })
  );
},
    async requestPhoneOTP(phone) {
      return await api("/auth/phone/request-otp", {
        method: "POST",
        body: { phone },
        auth: false,
      });
    },

    async verifyPhoneOTP(phone, otp) {
      return adopt(
        await api("/auth/phone/verify-otp", {
          method: "POST",
          body: { phone, otp },
          auth: false,
        })
      );
    },
    async register(fields) {
      return adopt(await api("/auth/register", { method: "POST", body: fields, auth: false }));
    },
    logout() {
      session.clear();
      setUser(null);
    },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const homeFor = (user) => (user.role === "citizen" ? "/app" : "/officer");
