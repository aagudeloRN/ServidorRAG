import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import Layout from './components/layout/Layout';
import Curation from './pages/Curation';
import UploadWizard from './pages/UploadWizard';
import Dashboard from './pages/Dashboard';
import Chat from './pages/Chat';
import Login from './pages/Login';
// import GraphExplorer from './pages/GraphExplorer'; // Now integrated in Curation

const PrivateRoute = () => {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? <Outlet /> : <Navigate to="/login" />;
};

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />

          <Route path="/" element={<Layout />}>
            <Route index element={<Navigate to="/chat" replace />} />
            <Route path="curation" element={<Curation />} />
            <Route path="chat" element={<Chat />} />
            {/* <Route path="explorer" element={<GraphExplorer />} /> */} {/* Now in Curation */}

            <Route element={<PrivateRoute />}>
              <Route path="upload" element={<UploadWizard />} />
              <Route path="dashboard" element={<Dashboard />} />
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
