import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Link, Route, Routes, useNavigate } from 'react-router-dom';
import Navigation from './components/Navigation';
import Footer from './components/Footer';
import Landing from './components/Landing';
import { Empty, Page, Spinner } from './components/ui';
import { AuthProvider, RequireAuth } from './lib/auth';
import { ConfigProvider, useConfig } from './lib/config';
import { I18nProvider, useI18n } from './lib/i18n';
import type { Role } from './types';

const LoginPage = lazy(() => import('./pages/LoginPage'));
const ProfilePage = lazy(() => import('./pages/ProfilePage'));
const AnalyzerPage = lazy(() => import('./pages/AnalyzerPage'));
const DiagnosisPage = lazy(() => import('./pages/DiagnosisPage'));
const HistoryPage = lazy(() => import('./pages/HistoryPage'));
const EncyclopediaPage = lazy(() => import('./pages/EncyclopediaPage'));
const CropPage = lazy(() => import('./pages/CropPage'));
const DiseasePage = lazy(() => import('./pages/DiseasePage'));
const MapPage = lazy(() => import('./pages/MapPage'));
const AIAgronom = lazy(() => import('./components/AIAgronom'));
const ShopPage = lazy(() => import('./pages/shop/ShopPage'));
const ProductPage = lazy(() => import('./pages/shop/ProductPage'));
const OrdersPage = lazy(() => import('./pages/shop/OrdersPage'));
const OrderPage = lazy(() => import('./pages/shop/OrderPage'));
const PharmacyApplyPage = lazy(() => import('./pages/pharmacy/PharmacyApplyPage'));
const PharmacyPanel = lazy(() => import('./pages/pharmacy/PharmacyPanel'));
const AgronomistPage = lazy(() => import('./pages/agronomist/AgronomistPage'));
const ReviewPage = lazy(() => import('./pages/agronomist/ReviewPage'));
const DiseaseEditorPage = lazy(() => import('./pages/agronomist/DiseaseEditorPage'));
const AdminPage = lazy(() => import('./pages/admin/AdminPage'));

const NotFound: React.FC = () => {
  const { t } = useI18n();
  return (
    <Page>
      <Empty title={t('Sahifa topilmadi')} action={<Link to="/" className="text-emerald-600 font-bold">{t('Bosh sahifaga')}</Link>} />
    </Page>
  );
};

const AppRoutes: React.FC = () => {
  const navigate = useNavigate();
  const config = useConfig();
  // the super admin passes every role check (RequireAuth), like on the backend
  const auth = (el: React.ReactNode, roles?: Role[]) => (
    <RequireAuth roles={roles}>{el}</RequireAuth>
  );
  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <Navigation />
      <main className="flex-grow">
        <Suspense fallback={<Spinner />}>
          <Routes>
            <Route path="/" element={<Landing onStart={() => navigate('/analyzer')} />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/profile" element={auth(<ProfilePage />)} />
            <Route path="/analyzer" element={auth(<AnalyzerPage />)} />
            <Route path="/diagnoses/:id" element={auth(<DiagnosisPage />)} />
            <Route path="/history" element={auth(<HistoryPage />)} />
            <Route path="/encyclopedia" element={<EncyclopediaPage />} />
            <Route path="/encyclopedia/:crop" element={<CropPage />} />
            <Route path="/disease/:slug" element={<DiseasePage />} />
            <Route path="/map" element={auth(<MapPage />)} />
            {config.chat_enabled && <Route path="/agronom" element={auth(<AIAgronom />)} />}
            {config.pharmacy_enabled && (
              <>
                <Route path="/shop" element={<ShopPage />} />
                <Route path="/shop/product/:id" element={<ProductPage />} />
                <Route path="/orders" element={auth(<OrdersPage />)} />
                <Route path="/orders/:id" element={auth(<OrderPage />)} />
                <Route path="/pharmacy/apply" element={auth(<PharmacyApplyPage />)} />
                <Route path="/pharmacy" element={auth(<PharmacyPanel />)} />
              </>
            )}
            <Route path="/agronomist" element={auth(<AgronomistPage />, ['agronomist', 'admin'])} />
            <Route path="/agronomist/diagnoses/:id" element={auth(<ReviewPage />, ['agronomist', 'admin'])} />
            <Route path="/agronomist/diseases/:id" element={auth(<DiseaseEditorPage />, ['agronomist', 'admin'])} />
            <Route path="/admin" element={auth(<AdminPage />, ['admin'])} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Suspense>
      </main>
      <Footer />
    </div>
  );
};

const App: React.FC = () => (
  <BrowserRouter>
    <I18nProvider>
      <ConfigProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ConfigProvider>
    </I18nProvider>
  </BrowserRouter>
);

export default App;
