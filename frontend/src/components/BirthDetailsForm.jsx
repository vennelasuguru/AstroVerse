import { useEffect, useState } from "react";
import { CheckCircle2, MapPin, RefreshCw, Search, Sparkles } from "lucide-react";
import { apiRequest } from "../api";

export default function BirthDetailsForm({
  onSubmit,
  submitLabel = "Generate South Indian Kundli",
  loading = false,
  allowSave = false,
  defaultSave = false,
  emptyDefaults = false,
  savedProfiles = [],
  initialValues = null,
}) {
  const [fullName, setFullName] = useState(initialValues?.full_name || initialValues?.label || "");
  const [gender, setGender] = useState(initialValues?.gender || "");
  const [birthDate, setBirthDate] = useState(
    initialValues?.birth_date ?? (emptyDefaults ? "" : "1998-05-14")
  );
  const [birthTime, setBirthTime] = useState(
    initialValues?.birth_time ?? (emptyDefaults ? "" : "09:30")
  );

  const [country, setCountry] = useState(
    initialValues?.country ?? (emptyDefaults ? "" : "India")
  );
  const [stateName, setStateName] = useState(
    initialValues?.state ?? (emptyDefaults ? "" : "Maharashtra")
  );
  const [district, setDistrict] = useState(
    initialValues?.district ?? (emptyDefaults ? "" : "Mumbai")
  );
  const [city, setCity] = useState(
    initialValues?.city ?? (emptyDefaults ? "" : "Mumbai")
  );
  const [area, setArea] = useState(initialValues?.area || "");
  const [streetAddress, setStreetAddress] = useState(initialValues?.street_address || "");

  const [searchQuery, setSearchQuery] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [searching, setSearching] = useState(false);

  const [resolvedPlace, setResolvedPlace] = useState(() => {
    if (initialValues?.latitude !== undefined && initialValues?.longitude !== undefined && initialValues?.timezone) {
      return {
        display_name: initialValues.location_name || "",
        latitude: initialValues.latitude,
        longitude: initialValues.longitude,
        timezone: initialValues.timezone,
        utc_offset_label: initialValues.utc_offset_label || "",
        coordinate_source: initialValues.coordinate_source || "Saved profile coordinates",
      };
    }
    return null;
  });

  const [saveProfile, setSaveProfile] = useState(Boolean(defaultSave));
  const [geocoding, setGeocoding] = useState(false);
  const [formError, setFormError] = useState("");

  useEffect(() => {
    if (initialValues) {
      setFullName(initialValues.full_name || initialValues.label || "");
      setGender(initialValues.gender || "");
      setBirthDate(initialValues.birth_date || (emptyDefaults ? "" : "1998-05-14"));
      setBirthTime(initialValues.birth_time || "09:30");
      setCountry(initialValues.country || "");
      setStateName(initialValues.state || "");
      setDistrict(initialValues.district || "");
      setCity(initialValues.city || initialValues.location_name?.split(",")[0] || "");
      setArea(initialValues.area || "");
      setStreetAddress(initialValues.street_address || "");
      if (initialValues.latitude !== undefined && initialValues.longitude !== undefined && initialValues.timezone) {
        setResolvedPlace({
          display_name: initialValues.location_name || "",
          latitude: initialValues.latitude,
          longitude: initialValues.longitude,
          timezone: initialValues.timezone,
          utc_offset_label: initialValues.utc_offset_label || "",
          coordinate_source: initialValues.coordinate_source || "Saved profile coordinates",
        });
      }
    }
  }, [initialValues]);

  useEffect(() => {
    const q = searchQuery.trim();
    if (q.length < 2) {
      setSuggestions([]);
      return;
    }
    let active = true;
    const timer = setTimeout(() => {
      setSearching(true);
      apiRequest(`/api/locations/autocomplete?q=${encodeURIComponent(q)}`, { token: "" })
        .then((res) => {
          if (active) setSuggestions(res.suggestions || []);
        })
        .catch(() => {
          if (active) setSuggestions([]);
        })
        .finally(() => {
          if (active) setSearching(false);
        });
    }, 320);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [searchQuery]);

  const invalidateResolution = () => {
    setResolvedPlace(null);
  };

  const applySavedProfile = (profile) => {
    setFullName(profile.full_name || profile.label || "");
    setGender(profile.gender || "");
    setBirthDate(profile.birth_date);
    setBirthTime(profile.birth_time);
    setCountry(profile.country || "");
    setStateName(profile.state || "");
    setDistrict(profile.district || "");
    setCity(profile.city || profile.location_name?.split(",")[0] || "");
    setArea(profile.area || "");
    setStreetAddress(profile.street_address || "");
    setResolvedPlace({
      display_name: profile.location_name,
      latitude: profile.latitude,
      longitude: profile.longitude,
      timezone: profile.timezone,
      utc_offset_label: profile.utc_offset_label || "",
      coordinate_source: profile.coordinate_source || "Saved birth profile",
    });
    setFormError("");
  };

  const handleSelectSuggestion = async (item) => {
    setShowDropdown(false);
    setSearchQuery("");
    setCountry(item.country || "");
    setStateName(item.state || "");
    setDistrict(item.district || "");
    setCity(item.city || "");
    setArea(item.area || "");
    setStreetAddress(item.street_address || "");
    setFormError("");

    // Resolve historical timezone offset for exact birth date & time
    try {
      const geo = await apiRequest("/api/locations/geocode", {
        method: "POST",
        body: {
          country: item.country || "",
          state: item.state || "",
          district: item.district || "",
          city: item.city || "",
          area: item.area || "",
          street_address: item.street_address || "",
          query: item.display_name || "",
          birth_date: birthDate || null,
          birth_time: birthTime || null,
        },
        token: "",
      });
      setResolvedPlace({
        display_name: geo.display_name || item.display_name,
        latitude: geo.latitude ?? item.latitude,
        longitude: geo.longitude ?? item.longitude,
        timezone: geo.timezone || item.timezone,
        utc_offset_label: geo.utc_offset_label || "",
        coordinate_source: geo.coordinate_source || item.source,
      });
    } catch {
      setResolvedPlace({
        display_name: item.display_name,
        latitude: item.latitude,
        longitude: item.longitude,
        timezone: item.timezone,
        utc_offset_label: "",
        coordinate_source: item.source || "Autocomplete selection",
      });
    }
  };

  const resolveLocationNow = async () => {
    setFormError("");
    if (!country.trim() && !city.trim() && !area.trim() && !streetAddress.trim()) {
      setFormError("Enter Country, State, District, City/Town/Village, Area/Locality, or Street Address first.");
      return null;
    }
    setGeocoding(true);
    try {
      const geo = await apiRequest("/api/locations/geocode", {
        method: "POST",
        body: {
          country: country.trim(),
          state: stateName.trim(),
          district: district.trim(),
          city: city.trim(),
          area: area.trim(),
          street_address: streetAddress.trim(),
          birth_date: birthDate || null,
          birth_time: birthTime || null,
        },
        token: "",
      });
      const resolved = {
        display_name: geo.display_name,
        latitude: geo.latitude,
        longitude: geo.longitude,
        timezone: geo.timezone,
        utc_offset_label: geo.utc_offset_label || "",
        coordinate_source: geo.coordinate_source || "Geocoded location",
      };
      setResolvedPlace(resolved);
      if (!country.trim() && geo.country) setCountry(geo.country);
      if (!stateName.trim() && geo.state) setStateName(geo.state);
      if (!district.trim() && geo.district) setDistrict(geo.district);
      if (!city.trim() && geo.city) setCity(geo.city);
      return resolved;
    } catch (err) {
      setResolvedPlace(null);
      setFormError(err.message);
      return null;
    } finally {
      setGeocoding(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError("");

    if (!fullName.trim()) {
      setFormError("Please enter Full Name.");
      return;
    }
    if (!birthDate) {
      setFormError("Please select Date of Birth.");
      return;
    }
    if (!birthTime) {
      setFormError("Please enter Exact Birth Time.");
      return;
    }
    if (!country.trim() || !stateName.trim() || !city.trim()) {
      setFormError("Please complete Country, State, and City/Town/Village (or select from autocomplete).");
      return;
    }

    let placeToUse = resolvedPlace;
    if (!placeToUse) {
      placeToUse = await resolveLocationNow();
      if (!placeToUse) return;
    }

    const composedLocation = [
      streetAddress.trim(),
      area.trim(),
      city.trim(),
      district.trim(),
      stateName.trim(),
      country.trim(),
    ]
      .filter(Boolean)
      .join(", ");

    onSubmit({
      full_name: fullName.trim(),
      label: fullName.trim(),
      gender: gender || null,
      birth_date: birthDate,
      birth_time: birthTime,
      country: country.trim(),
      state: stateName.trim(),
      district: district.trim() || null,
      city: city.trim(),
      area: area.trim() || null,
      street_address: streetAddress.trim() || null,
      location_name: composedLocation || placeToUse.display_name,
      latitude: placeToUse.latitude,
      longitude: placeToUse.longitude,
      timezone: placeToUse.timezone,
      coordinate_source: placeToUse.coordinate_source,
      save: allowSave ? saveProfile : false,
    });
  };

  return (
    <form className="cosmic-form" onSubmit={handleSubmit}>
      {savedProfiles.length > 0 && (
        <div className="quick-fill-bar">
          <span className="muted-xs">Load saved birth profile:</span>
          <div className="chip-row">
            {savedProfiles.map((profile) => (
              <button
                type="button"
                key={profile.id}
                className="chip-btn"
                onClick={() => applySavedProfile(profile)}
              >
                {profile.full_name || profile.label} ({profile.birth_date})
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="form-grid-3">
        <div className="field">
          <label htmlFor="bd-fullname">Full Name *</label>
          <input
            id="bd-fullname"
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="e.g., Aarav Sharma"
            maxLength={120}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-date">Date of Birth *</label>
          <input
            id="bd-date"
            type="date"
            min="1900-01-01"
            max="2050-12-31"
            value={birthDate}
            onChange={(e) => {
              setBirthDate(e.target.value);
              invalidateResolution();
            }}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-time">Exact Birth Time (local) *</label>
          <input
            id="bd-time"
            type="time"
            step="1"
            value={birthTime}
            onChange={(e) => {
              setBirthTime(e.target.value);
              invalidateResolution();
            }}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-gender">Gender (optional)</label>
          <select
            id="bd-gender"
            value={gender}
            onChange={(e) => setGender(e.target.value)}
          >
            <option value="">Prefer not to specify</option>
            <option value="Female">Female</option>
            <option value="Male">Male</option>
            <option value="Non-binary">Non-binary</option>
            <option value="Other">Other</option>
          </select>
        </div>
      </div>

      {/* Location Autocomplete Search */}
      <div className="field city-autocomplete">
        <label htmlFor="bd-geo-search">Quick Location Autocomplete (searches street, area, district, city, state, country)</label>
        <div className="input-with-icon">
          <Search size={15} className="input-icon" />
          <input
            id="bd-geo-search"
            type="text"
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setShowDropdown(true);
            }}
            onFocus={() => setShowDropdown(true)}
            onBlur={() => setTimeout(() => setShowDropdown(false), 220)}
            placeholder="Type locality, town, or address (e.g., Banjara Hills Hyderabad, Mylapore Chennai, Brooklyn NY)..."
            autoComplete="off"
          />
        </div>
        {showDropdown && (searching || suggestions.length > 0) && (
          <div className="city-dropdown">
            {searching && suggestions.length === 0 ? (
              <div className="city-option muted-xs">Searching places...</div>
            ) : (
              suggestions.map((item, idx) => (
                <button
                  type="button"
                  key={`${item.latitude}-${item.longitude}-${idx}`}
                  className="city-option"
                  onMouseDown={() => handleSelectSuggestion(item)}
                >
                  <span>{item.display_name}</span>
                  <small className="muted-xs" style={{ flexShrink: 0 }}>{item.timezone}</small>
                </button>
              ))
            )}
          </div>
        )}
      </div>

      {/* Structured Birthplace Address Fields */}
      <div className="form-grid-3">
        <div className="field">
          <label htmlFor="bd-country">Country *</label>
          <input
            id="bd-country"
            type="text"
            value={country}
            onChange={(e) => {
              setCountry(e.target.value);
              invalidateResolution();
            }}
            placeholder="India"
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-state">State *</label>
          <input
            id="bd-state"
            type="text"
            value={stateName}
            onChange={(e) => {
              setStateName(e.target.value);
              invalidateResolution();
            }}
            placeholder="Maharashtra"
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-district">District *</label>
          <input
            id="bd-district"
            type="text"
            value={district}
            onChange={(e) => {
              setDistrict(e.target.value);
              invalidateResolution();
            }}
            placeholder="Mumbai Suburban"
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-city">City / Town / Village *</label>
          <input
            id="bd-city"
            type="text"
            value={city}
            onChange={(e) => {
              setCity(e.target.value);
              invalidateResolution();
            }}
            placeholder="Mumbai"
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-area">Area / Locality *</label>
          <input
            id="bd-area"
            type="text"
            value={area}
            onChange={(e) => {
              setArea(e.target.value);
              invalidateResolution();
            }}
            placeholder="Andheri West"
            required
          />
        </div>

        <div className="field">
          <label htmlFor="bd-street">Street / Full Address *</label>
          <input
            id="bd-street"
            type="text"
            value={streetAddress}
            onChange={(e) => {
              setStreetAddress(e.target.value);
              invalidateResolution();
            }}
            placeholder="Link Road, Near Hospital / Landmark"
            required
          />
        </div>
      </div>

      <div className="form-inline-row">
        <button
          type="button"
          className="secondary-btn compact-btn"
          onClick={resolveLocationNow}
          disabled={geocoding}
        >
          <MapPin size={15} />
          <span>{geocoding ? "Geocoding Place..." : resolvedPlace ? "Re-verify Location & Timezone" : "Resolve Location & Timezone"}</span>
        </button>
      </div>

      {resolvedPlace && (
        <div className="resolved-location-card">
          <div>
            <div className="inline-title" style={{ marginBottom: 4 }}>
              <CheckCircle2 size={16} className="gold" />
              <strong>Selected Birthplace Resolved</strong>
            </div>
            <p className="muted-sm">{resolvedPlace.display_name}</p>
            <p className="muted-xs" style={{ marginTop: 4 }}>
              Coordinates: <strong>{resolvedPlace.latitude}°, {resolvedPlace.longitude}°</strong> ·
              Historical Timezone: <strong>{resolvedPlace.timezone}</strong>{" "}
              {resolvedPlace.utc_offset_label ? `(${resolvedPlace.utc_offset_label})` : ""} ·{" "}
              Source: {resolvedPlace.coordinate_source}
            </p>
          </div>
          <button
            type="button"
            className="secondary-btn compact-btn"
            onClick={() => setResolvedPlace(null)}
          >
            <RefreshCw size={13} /> Change Location
          </button>
        </div>
      )}

      {allowSave && (
        <div className="toggle-row">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={saveProfile}
              onChange={(e) => setSaveProfile(e.target.checked)}
            />
            <span>Save birth details, exact coordinates, historical timezone &amp; Kundli report to my account</span>
          </label>
        </div>
      )}

      {formError && <div className="error-banner">{formError}</div>}

      <button type="submit" className="primary-btn" disabled={loading || geocoding}>
        <Sparkles size={16} />
        <span>{loading ? "Calculating..." : submitLabel}</span>
      </button>
    </form>
  );
}
