<script setup>
import Swal from "sweetalert2";
import { reactive, ref } from "vue";
import { clearAuthSession, login, registerStaff } from "../api/auth.js";

const props = defineProps({ mode: { type: String, required: true } });
const loading = ref(false);
const loginForm = reactive({ email: "", password: "" });
const registerForm = reactive({ name: "", email: "", password: "", confirmPassword: "" });

function navigate(path) { window.location.href = path; }
function notifyError(title) {
  Swal.fire({ toast:true, position:"top-end", icon:"error", title, timer:2500, showConfirmButton:false, scrollbarPadding:false, heightAuto:false });
}

async function handleLogin() {
  if (!loginForm.email || !loginForm.password) return notifyError("Enter email and password");
  loading.value = true;
  try {
    const result = await login(loginForm.email, loginForm.password);
    if (result.user?.role !== "WORKER") {
      clearAuthSession();
      throw new Error("KWE staff access required");
    }
    navigate("/staff");
  } catch (error) {
    notifyError(error.message || "Login failed");
  } finally { loading.value = false; }
}

async function handleRegister() {
  if (!registerForm.name || !registerForm.email || !registerForm.password) return notifyError("Complete all required fields");
  if (registerForm.password !== registerForm.confirmPassword) return notifyError("Passwords do not match");
  if (registerForm.password.length < 8) return notifyError("Password must contain at least 8 characters");
  loading.value = true;
  try {
    await registerStaff(registerForm.name, registerForm.email, registerForm.password);
    await Swal.fire({ icon:"success", title:"Account created", text:"You can now sign in to the KWE staff workspace.", timer:1800, showConfirmButton:false });
    navigate("/login");
  } catch (error) {
    notifyError(error.message || "Registration failed");
  } finally { loading.value = false; }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <img src="/kwe_logos.svg" alt="KWE" class="auth-logo" />
      <template v-if="mode === 'login'">
        <h1>Staff Login</h1>
        <p>Sign in to access the KWE staff workspace.</p>
        <form class="auth-form" @submit.prevent="handleLogin">
          <label>Email<input v-model="loginForm.email" type="email" placeholder="staff@example.com" /></label>
          <label>Password<input v-model="loginForm.password" type="password" placeholder="Enter your password" /></label>
          <button type="submit" class="primary-btn" :disabled="loading">{{ loading ? "Signing in..." : "Login" }}</button>
        </form>
        <div class="auth-links">No account? <a href="/register">Register</a> · <a href="/customer">Customer portal</a></div>
      </template>
      <template v-else>
        <h1>Create Staff Account</h1>
        <p>Register an account for the KWE staff workspace.</p>
        <form class="auth-form" @submit.prevent="handleRegister">
          <label>Name<input v-model="registerForm.name" type="text" placeholder="Full name" /></label>
          <label>Email<input v-model="registerForm.email" type="email" placeholder="staff@example.com" /></label>
          <label>Password<input v-model="registerForm.password" type="password" placeholder="Create a password" /></label>
          <label>Confirm Password<input v-model="registerForm.confirmPassword" type="password" placeholder="Repeat password" /></label>
          <button type="submit" class="primary-btn" :disabled="loading">{{ loading ? "Creating account..." : "Register" }}</button>
        </form>
        <div class="auth-links">Already registered? <a href="/login">Login</a></div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.auth-page { min-height:100%; display:flex; align-items:center; justify-content:center; padding:28px; background:#f4f7fb; box-sizing:border-box; }
.auth-card { width:100%; max-width:430px; padding:34px; border:1px solid #e2e8f0; border-radius:16px; background:#fff; box-shadow:0 12px 35px rgba(15,23,42,.08); box-sizing:border-box; }
.auth-logo { width:auto; height:32px; object-fit:contain; margin-bottom:24px; }
.auth-card h1 { margin:0 0 8px; font-size:24px; color:#172033; }
.auth-card > p { margin:0 0 24px; color:#64748b; font-size:13px; }
.auth-form { display:flex; flex-direction:column; gap:15px; }
.auth-form label { display:flex; flex-direction:column; gap:7px; color:#344054; font-size:12px; font-weight:600; }
input { width:100%; box-sizing:border-box; border:1px solid #d9e0e9; border-radius:8px; padding:11px 12px; background:#fff; color:#172033; font:inherit; outline:none; }
input:focus { border-color:#0b5cab; box-shadow:0 0 0 3px rgba(11,92,171,.08); }
.primary-btn { margin-top:4px; border:0; border-radius:8px; padding:11px 16px; background:#0b5cab; color:#fff; font-weight:650; cursor:pointer; }
.primary-btn:disabled { opacity:.55; cursor:not-allowed; }
.auth-links { margin-top:20px; color:#64748b; font-size:12px; text-align:center; }
.auth-links a { color:#0b5cab; text-decoration:none; font-weight:600; }
</style>
