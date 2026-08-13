import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import Layout from './components/Layout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Cases from './pages/Cases';
import CaseDetail from './pages/CaseDetail';
import CaseNew from './pages/CaseNew';
import Suspects from './pages/Suspects';
import SuspectDetail from './pages/SuspectDetail';
import Wizard from './pages/Wizard';
import ModelInsights from './pages/ModelInsights';
import NotFound from './pages/NotFound';

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route element={<Layout />}>
              <Route path="/" element={<Dashboard />} />
              <Route path="/cases" element={<Cases />} />
              <Route path="/cases/new" element={<CaseNew />} />
              <Route path="/cases/:id" element={<CaseDetail />} />
              <Route path="/suspects" element={<Suspects />} />
              <Route path="/suspects/:id" element={<SuspectDetail />} />
              <Route path="/investigate" element={<Wizard />} />
              <Route path="/model-insights" element={<ModelInsights />} />
              <Route path="*" element={<NotFound />} />
            </Route>
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
