import { useEffect, useMemo, useState } from "react";
import { GeoJSON, MapContainer, TileLayer } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import "./App.css";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

function formatValue(value) {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Да" : "Нет";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function getObjectTitle(feature) {
  const props = feature?.properties || {};
  const attrs = props.attributes || {};
  return attrs.name || attrs.district || props.object_id || "Без названия";
}

function App() {
  const [data, setData] = useState({ type: "FeatureCollection", features: [] });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [selectedType, setSelectedType] = useState("all");
  const [selectedObjectId, setSelectedObjectId] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);

  const loadObjects = async () => {
    try {
      setError("");
      const response = await fetch(`${API_BASE}/api/objects`);
      if (!response.ok) {
        throw new Error("Не удалось загрузить объекты");
      }
      const json = await response.json();
      setData(json);
    } catch (err) {
      setError(err.message || "Ошибка загрузки данных");
    }
  };

  useEffect(() => {
    loadObjects();
  }, []);

  const allFeatures = data?.features || [];

  const objectTypes = useMemo(() => {
    const types = allFeatures
      .map((feature) => feature.properties?.object_type)
      .filter(Boolean);
    return ["all", ...new Set(types)];
  }, [allFeatures]);

  const filteredFeatures = useMemo(() => {
    if (selectedType === "all") return allFeatures;
    return allFeatures.filter(
      (feature) => feature.properties?.object_type === selectedType
    );
  }, [allFeatures, selectedType]);

  const filteredData = useMemo(
    () => ({
      type: "FeatureCollection",
      features: filteredFeatures,
    }),
    [filteredFeatures]
  );

  useEffect(() => {
    if (
      selectedObjectId &&
      !filteredFeatures.some(
        (feature) => feature.properties?.object_id === selectedObjectId
      )
    ) {
      setSelectedObjectId(null);
    }
  }, [filteredFeatures, selectedObjectId]);

  const selectedObject = useMemo(() => {
    return filteredFeatures.find(
      (feature) => feature.properties?.object_id === selectedObjectId
    );
  }, [filteredFeatures, selectedObjectId]);

  const handleUpload = async () => {
    if (!selectedFile) {
      setError("Сначала выберите файл GeoJSON");
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      setLoading(true);
      setError("");
      setSuccess("");

      const response = await fetch(`${API_BASE}/api/datasets/upload`, {
        method: "POST",
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Ошибка загрузки файла");
      }

      setSuccess(
        `Загрузка завершена: добавлено ${result.inserted}, пропущено ${result.skipped}, ошибок ${result.errors_count}`
      );
      setSelectedFile(null);
      setSelectedObjectId(null);
      await loadObjects();
    } catch (err) {
      setError(err.message || "Ошибка загрузки файла");
    } finally {
      setLoading(false);
    }
  };

  const onEachFeature = (feature, layer) => {
    const props = feature.properties || {};
    const attrs = props.attributes || {};

    layer.on("click", () => {
      setSelectedObjectId(props.object_id);
    });

    const title = attrs.name || attrs.district || props.object_id || "Объект";

    layer.bindPopup(`
      <div style="min-width: 220px;">
        <strong>${title}</strong><br/>
        Тип: ${props.object_type || "—"}<br/>
        ID: ${props.object_id || "—"}<br/>
        Источник: ${props.source_name || "—"}
      </div>
    `);
  };

  const selectedAttributes = selectedObject
    ? Object.entries(selectedObject.properties?.attributes || {}).filter(
        ([key]) => !["object_id", "object_type", "source_name"].includes(key)
      )
    : [];

  return (
    <div className="app">
      <header className="header">
        <h1>ИС пространственного развития территории</h1>
        <p>Прототип загрузки, отображения и фильтрации пространственных данных</p>
      </header>

      {error && <div className="message error">{error}</div>}
      {success && <div className="message success">{success}</div>}

      <div className="layout">
        <aside className="sidebar">
          <h2>Управление данными</h2>

          <div className="upload-box">
            <label htmlFor="geojson-upload">Загрузка GeoJSON</label>
            <input
              id="geojson-upload"
              type="file"
              accept=".geojson,.json"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            />
            <button onClick={handleUpload} disabled={loading}>
              {loading ? "Загрузка..." : "Загрузить файл"}
            </button>
          </div>

          <div className="filter-box">
            <label htmlFor="type-filter">Фильтр по типу объекта</label>
            <select
              id="type-filter"
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
            >
              {objectTypes.map((type) => (
                <option key={type} value={type}>
                  {type === "all" ? "Все типы" : type}
                </option>
              ))}
            </select>
          </div>

          <div className="counter">
            Найдено объектов: <strong>{filteredFeatures.length}</strong>
          </div>

          {filteredFeatures.length === 0 ? (
            <div className="empty-state">
              Нет объектов для отображения. Проверь фильтр или загрузку данных.
            </div>
          ) : (
            <ul className="object-list">
              {filteredFeatures.map((feature) => {
                const props = feature.properties || {};
                const attrs = props.attributes || {};

                return (
                  <li
                    key={props.id || props.object_id}
                    className={selectedObjectId === props.object_id ? "active-item" : ""}
                    onClick={() => setSelectedObjectId(props.object_id)}
                  >
                    <div className="item-title">{getObjectTitle(feature)}</div>
                    <div className="item-meta">Тип: {props.object_type || "—"}</div>
                    <div className="item-meta">ID: {props.object_id || "—"}</div>
                    <div className="item-meta">Источник: {props.source_name || "—"}</div>
                    {attrs.line_uid && (
                      <div className="item-meta">Линия: {attrs.line_uid}</div>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </aside>

        <main className="map-wrap">
          <MapContainer
            center={[55.751244, 37.618423]}
            zoom={10}
            scrollWheelZoom={true}
            className="map"
          >
            <TileLayer
              attribution='&copy; OpenStreetMap contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <GeoJSON
              key={`${selectedType}-${filteredFeatures.length}`}
              data={filteredData}
              onEachFeature={onEachFeature}
            />
          </MapContainer>
        </main>

        <aside className="details-panel">
          <div className="details-box">
            {selectedObject ? (
              <>
                <h3>{getObjectTitle(selectedObject)}</h3>
                <p><strong>Тип:</strong> {selectedObject.properties?.object_type || "—"}</p>
                <p><strong>ID:</strong> {selectedObject.properties?.object_id || "—"}</p>
                <p><strong>Источник:</strong> {selectedObject.properties?.source_name || "—"}</p>

                {selectedObject.properties?.attributes?.name_en && (
                  <p><strong>Название (EN):</strong> {selectedObject.properties.attributes.name_en}</p>
                )}

                {selectedObject.properties?.attributes?.line_uid && (
                  <p><strong>Линия:</strong> {selectedObject.properties.attributes.line_uid}</p>
                )}

                <div className="attributes-block">
                  <h4>Атрибуты объекта</h4>
                  {selectedAttributes.length === 0 ? (
                    <p className="muted-text">Дополнительные атрибуты отсутствуют.</p>
                  ) : (
                    <ul className="attributes-list">
                      {selectedAttributes.map(([key, value]) => (
                        <li key={key}>
                          <span className="attr-key">{key}</span>
                          <span className="attr-value">{formatValue(value)}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </>
            ) : (
              <>
                <h3>Информация об объекте</h3>
                <p className="muted-text">
                  Выберите объект в списке слева или нажмите на него на карте.
                </p>
              </>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export default App;