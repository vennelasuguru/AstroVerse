import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Layout from "./components/Layout";
import HomePage from "./pages/HomePage";
import HoroscopesPage from "./pages/HoroscopesPage";
import KundliToolsPage from "./pages/KundliToolsPage";
import RashiCalculatorPage from "./pages/RashiCalculatorPage";
import PersonalHoroscopePage from "./pages/PersonalHoroscopePage";
import RashiPredictions2027Page from "./pages/RashiPredictions2027Page";
import AiChatPage from "./pages/AiChatPage";
import BookingPage from "./pages/BookingPage";
import { LoginPage, RegisterPage } from "./pages/AuthPages";
import DashboardPage from "./pages/DashboardPage";
import AdminPage from "./pages/AdminPage";
import "./App.css";

function PublicAuthRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) {
    return <AuthVerificationScreen />;
  }
  if (user) {
    return <Navigate to={user.role === "admin" ? "/admin" : "/dashboard"} replace />;
  }
  return children;
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public Full-Screen Auth Routes (No Sidebar, Header, or Footer) */}
          <Route
            path="/login"
            element={
              <PublicAuthRoute>
                <LoginPage />
              </PublicAuthRoute>
            }
          />
          <Route
            path="/register"
            element={
              <PublicAuthRoute>
                <RegisterPage />
              </PublicAuthRoute>
            }
          />

          {/* Public application routes; account checks remain within features that need them. */}
          <Route element={<Layout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/horoscopes" element={<HoroscopesPage />} />
            <Route path="/kundli" element={<KundliToolsPage />} />
            <Route path="/rashi-calculator" element={<RashiCalculatorPage />} />
            <Route path="/personal-horoscope" element={<PersonalHoroscopePage />} />
            <Route path="/rashi-predictions-2027" element={<RashiPredictions2027Page />} />
            <Route path="/ai-chat" element={<AiChatPage />} />
            <Route path="/book" element={<BookingPage />} />
            <Route path="/bookings" element={<BookingPage />} />
            <Route path="/dashboard" element={<DashboardPage initialTab="bookings" />} />
            <Route path="/profile" element={<DashboardPage initialTab="profiles" />} />
            <Route path="/admin" element={<AdminPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
