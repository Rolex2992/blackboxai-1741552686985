import { useState, useEffect } from 'react'
import {
  ChartBarIcon,
  TrendingUpIcon,
  TrendingDownIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon,
} from '@heroicons/react/24/outline'
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { useAuthStore } from '../stores/authStore'

// Mock data - reemplazar con datos reales de la API
const mockSalesData = [
  { date: '2024-01-01', ventas: 120, prediccion: 115 },
  { date: '2024-01-02', ventas: 135, prediccion: 130 },
  { date: '2024-01-03', ventas: 145, prediccion: 140 },
  { date: '2024-01-04', ventas: 128, prediccion: 135 },
  { date: '2024-01-05', ventas: 160, prediccion: 155 },
  { date: '2024-01-06', ventas: 175, prediccion: 170 },
  { date: '2024-01-07', ventas: 142, prediccion: 150 },
]

const mockTopProducts = [
  { name: 'Pan Blanco', ventas: 450, cambio: 12 },
  { name: 'Croissant', ventas: 320, cambio: -5 },
  { name: 'Baguette', ventas: 280, cambio: 8 },
  { name: 'Pan Dulce', ventas: 240, cambio: 15 },
]

export default function Dashboard() {
  const { user } = useAuthStore()
  const [stats, setStats] = useState({
    ventasHoy: 0,
    prediccionManana: 0,
    alertasActivas: 0,
    eficiencia: 0,
  })

  useEffect(() => {
    // Simular carga de datos
    setStats({
      ventasHoy: 1245,
      prediccionManana: 1380,
      alertasActivas: 3,
      eficiencia: 87,
    })
  }, [])

  const cambioVentas = ((stats.prediccionManana - stats.ventasHoy) / stats.ventasHoy * 100).toFixed(1)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">
          Dashboard - {user?.bakery_name || 'Mi Panadería'}
        </h1>
        <p className="text-gray-600 mt-2">
          Resumen de operaciones y predicciones para hoy
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Ventas Hoy */}
        <div className="stat-card stat-card-success">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Ventas Hoy</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">
                {stats.ventasHoy.toLocaleString()}
              </p>
              <p className="text-sm text-gray-500 mt-1">unidades</p>
            </div>
            <div className="p-3 bg-green-100 rounded-full">
              <ChartBarIcon className="h-8 w-8 text-green-600" />
            </div>
          </div>
        </div>

        {/* Predicción Mañana */}
        <div className="stat-card stat-card-info">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Predicción Mañana</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">
                {stats.prediccionManana.toLocaleString()}
              </p>
              <div className="flex items-center mt-1">
                {parseFloat(cambioVentas) > 0 ? (
                  <>
                    <TrendingUpIcon className="h-4 w-4 text-green-500 mr-1" />
                    <span className="text-sm text-green-600">+{cambioVentas}%</span>
                  </>
                ) : (
                  <>
                    <TrendingDownIcon className="h-4 w-4 text-red-500 mr-1" />
                    <span className="text-sm text-red-600">{cambioVentas}%</span>
                  </>
                )}
              </div>
            </div>
            <div className="p-3 bg-blue-100 rounded-full">
              <TrendingUpIcon className="h-8 w-8 text-blue-600" />
            </div>
          </div>
        </div>

        {/* Alertas Activas */}
        <div className="stat-card stat-card-warning">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Alertas Activas</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">
                {stats.alertasActivas}
              </p>
              <p className="text-sm text-gray-500 mt-1">requieren atención</p>
            </div>
            <div className="p-3 bg-yellow-100 rounded-full">
              <ExclamationTriangleIcon className="h-8 w-8 text-yellow-600" />
            </div>
          </div>
        </div>

        {/* Eficiencia */}
        <div className="stat-card stat-card-success">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Eficiencia</p>
              <p className="text-3xl font-bold text-gray-900 mt-2">
                {stats.eficiencia}%
              </p>
              <p className="text-sm text-gray-500 mt-1">objetivo: 80%</p>
            </div>
            <div className="p-3 bg-green-100 rounded-full">
              <CheckCircleIcon className="h-8 w-8 text-green-600" />
            </div>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Ventas vs Predicciones */}
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Ventas vs Predicciones (Última Semana)</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={mockSalesData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="ventas" stroke="#10b981" strokeWidth={2} name="Ventas Reales" />
              <Line type="monotone" dataKey="prediccion" stroke="#3b82f6" strokeWidth={2} strokeDasharray="5 5" name="Predicción" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Top Productos */}
        <div className="card">
          <h3 className="text-lg font-semibold mb-4">Productos Más Vendidos</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={mockTopProducts}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="ventas" fill="#f59e42" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Alertas Recientes */}
      <div className="card">
        <h3 className="text-lg font-semibold mb-4">Alertas Recientes</h3>
        <div className="space-y-3">
          <div className="alert alert-warning">
            <div className="flex items-start">
              <ExclamationTriangleIcon className="h-5 w-5 mr-3 mt-0.5" />
              <div>
                <p className="font-medium">Stock Bajo: Pan Blanco</p>
                <p className="text-sm mt-1">Aumentar producción en 20% para mañana según predicción</p>
              </div>
            </div>
          </div>

          <div className="alert alert-info">
            <div className="flex items-start">
              <TrendingUpIcon className="h-5 w-5 mr-3 mt-0.5" />
              <div>
                <p className="font-medium">Alta Demanda Prevista: Croissants</p>
                <p className="text-sm mt-1">Evento local detectado - Se espera +30% de ventas</p>
              </div>
            </div>
          </div>

          <div className="alert alert-success">
            <div className="flex items-start">
              <CheckCircleIcon className="h-5 w-5 mr-3 mt-0.5" />
              <div>
                <p className="font-medium">Optimización Exitosa</p>
                <p className="text-sm mt-1">Reducción de desperdicio: 15% esta semana</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Recomendaciones */}
      <div className="card bg-gradient-to-r from-primary-50 to-primary-100 border-l-4 border-primary-500">
        <h3 className="text-lg font-semibold mb-3 text-primary-900">Recomendaciones de IA</h3>
        <ul className="space-y-2">
          <li className="flex items-start text-sm">
            <span className="text-primary-600 mr-2">•</span>
            <span>Aumentar producción de baguettes en 15% para el fin de semana</span>
          </li>
          <li className="flex items-start text-sm">
            <span className="text-primary-600 mr-2">•</span>
            <span>Reducir pedido de harina común en 10% - inventario alto</span>
          </li>
          <li className="flex items-start text-sm">
            <span className="text-primary-600 mr-2">•</span>
            <span>Clima lluvioso previsto - incrementar productos de temporada</span>
          </li>
        </ul>
      </div>
    </div>
  )
}
