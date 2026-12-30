(() => {
  const minute = 60000,
    ttl = 30 * minute,
    retryAfter = minute,
    configFile = "/outage-warning-br.json",
    gfsBase = "https://api.open-meteo.com/v1/gfs",
    gfsDocs = "https://open-meteo.com/en/docs/gfs-api",
    aneelDocs = "https://dadosabertos.aneel.gov.br/";

  const parseConfig = (body) => {
    if (
      !Number.isInteger(body?.year) ||
      !body.cities ||
      typeof body.cities !== "object" ||
      Array.isArray(body.cities)
    )
      throw Error("Unreadable wind warning table");
    const cities = {};
    for (const [id, pair] of Object.entries(body.cities)) {
      if (
        !/^\d{7}$/.test(id) ||
        !Array.isArray(pair) ||
        pair.length !== 2 ||
        !pair.every((v) => Number.isFinite(v) && v >= 20 && v <= 120)
      )
        throw Error("Unreadable city threshold");
      cities[id] = [pair[0], pair[1]];
    }
    if (!Object.keys(cities).length) throw Error("No cities in wind warning table");
    return { year: body.year, cities };
  };

  const forecastUrl = (lat, lng) => {
    if (!Number.isFinite(lat) || !Number.isFinite(lng))
      throw Error("Invalid coordinates");
    const params = new URLSearchParams({
      latitude: lat.toFixed(4),
      longitude: lng.toFixed(4),
      daily: "wind_gusts_10m_max",
      timezone: "America/Sao_Paulo",
      forecast_days: "3",
    });
    return gfsBase + "?" + params.toString();
  };

  // Format a timestamp as YYYY-MM-DD in Brazil time (UTC-3, no DST since 2019).
  const brazilDate = (ms, addDays = 0) =>
    new Date(ms - 3 * 3600000 + addDays * 86400000).toISOString().slice(0, 10);

  const parseForecast = (body) => {
    const times = body?.daily?.time,
      gusts = body?.daily?.wind_gusts_10m_max;
    if (!Array.isArray(times) || !Array.isArray(gusts) || times.length !== gusts.length)
      throw Error("Unreadable GFS forecast");
    const byDay = {};
    for (let i = 0; i < times.length; i++) {
      const day = String(times[i] || ""),
        val = gusts[i];
      if (!/^\d{4}-\d\d-\d\d$/.test(day)) continue;
      if (Number.isFinite(val) && val >= 0 && val < 400) byDay[day] = val;
    }
    if (!Object.keys(byDay).length) throw Error("No valid gust values");
    return byDay;
  };

  const evaluate = (thresholds, byDay, nowMs) => {
    const [level24, level48] = thresholds,
      d1 = brazilDate(nowMs, 1),
      d2 = brazilDate(nowMs, 2),
      g1 = Object.hasOwn(byDay, d1) ? byDay[d1] : null,
      g2 = Object.hasOwn(byDay, d2) ? byDay[d2] : null;
    if (g1 == null && g2 == null) throw Error("Forecast missing next two days");
    const days = [
      { lead: 24, date: d1, gust: g1, level: level24, alert: g1 != null && g1 >= level24 },
      { lead: 48, date: d2, gust: g2, level: level48, alert: g2 != null && g2 >= level48 },
    ];
    return {
      active: days.some((d) => d.alert),
      days,
    };
  };

  const fmtDay = (iso, locale) =>
    new Date(iso + "T12:00:00Z").toLocaleDateString(locale, {
      timeZone: "UTC",
      day: "numeric",
      month: "short",
    });

  const fmtSpeed = (val, locale) =>
    val.toLocaleString(locale, {
      minimumFractionDigits: 0,
      maximumFractionDigits: 1,
    }) + " km/h";

  const renderResult = (cityId, year, result, { t, locale, ext, open }) => {
    const loc = locale(),
      title =
        '<h2 class="near">' +
        t("Vento e quedas de energia", "Wind and power outages") +
        "</h2>",
      leadName = (d) =>
        (d.lead === 24 ? t("Amanhã", "Tomorrow") : t("Depois de amanhã", "Day after tomorrow")) +
        " (" +
        fmtDay(d.date, loc) +
        ")",
      dayLines = result.days
        .filter((d) => d.gust != null)
        .map(
          (d) =>
            leadName(d) +
            ": " +
            t("rajadas previstas de até ", "forecast gusts up to ") +
            "<b>" +
            fmtSpeed(d.gust, loc) +
            "</b>" +
            t(" (nível da cidade: ", " (city level: ") +
            fmtSpeed(d.level, loc) +
            ")" +
            (d.alert ? t(" · aviso", " · warning") : ""),
        );

    let summary;
    if (result.active) {
      const hit = result.days
        .filter((d) => d.alert)
        .map((d) => leadName(d) + " · " + fmtSpeed(d.gust, loc))
        .join(" · ");
      summary =
        '<div class="medical"><p><b>' +
        t("Previsão de vento forte.", "Strong wind forecast.") +
        "</b> " +
        t(
          "Uma queda grande de energia é mais provável do que em um dia comum, mas a maioria destes avisos passa sem queda.",
          "A large outage is more likely than on a normal day, but most of these alerts pass without one.",
        ) +
        "</p><p>" +
        hit +
        "</p></div>";
    } else {
      summary =
        "<p>" +
        t(
          "Sem aviso de vento forte para amanhã ou depois.",
          "No strong-wind warning for tomorrow or the day after.",
        ) +
        "</p>";
    }

    const details = [
      ...dayLines,
      t(
        "Sem aviso não significa sem queda: no teste de 2025–2026 em 33 cidades do Sul e Sudeste, cerca de três em cada quatro dias de queda grande ocorreram sem aviso de vento.",
        "No warning does not mean no outage: in the 2025–2026 test across 33 South and Southeast cities, about three in four large outage days had no wind warning.",
      ),
      t(
        `Nível por cidade calibrado nas previsões GFS de ${year} (cerca de 10 avisos por ano) e testado nos registros da ANEEL de 2025–2026. Não dispara notificações por e-mail.`,
        `Per-city level set on ${year} GFS forecasts (about 10 alerts a year) and tested on 2025–2026 ANEEL outage records. Does not trigger email alerts.`,
      ),
    ];

    return (
      title +
      '<div id="outageWarn">' +
      summary +
      '<details class="projection" data-city="' +
      cityId +
      '"' +
      (open ? " open" : "") +
      "><summary>" +
      t("Ver detalhes", "View details") +
      '</summary><p class="explain">' +
      details.join('</p><p class="explain">') +
      "<br>" +
      ext(gfsDocs, "Open-Meteo GFS") +
      " · " +
      ext(aneelDocs, "ANEEL") +
      "</p></details></div>"
    );
  };

  const defaultFetchJson = async (url) => {
    const opts = {
      credentials: "omit",
      referrerPolicy: "no-referrer",
    };
    if (typeof AbortSignal !== "undefined" && AbortSignal.timeout)
      opts.signal = AbortSignal.timeout(15000);
    const response = await fetch(url, opts);
    if (!response.ok) throw Error("HTTP " + response.status);
    return response.json();
  };

  window.geowatchOutageWarning = ({
    get,
    fetchJson = defaultFetchJson,
    t,
    locale,
    ext,
    onUpdate,
    now = Date.now,
  }) => {
    let book = null,
      bookState = "",
      bookFailedAt = 0;
    const cache = new Map(),
      pending = new Set(),
      failed = new Map();

    const loadBook = () => {
      if (book || bookState === "pending") return;
      if (bookState === "failed" && now() - bookFailedAt < retryAfter) return;
      bookState = "pending";
      get(configFile)
        .then((raw) => {
          book = parseConfig(raw);
          bookState = "ready";
          onUpdate();
        })
        .catch(() => {
          bookState = "failed";
          bookFailedAt = now();
          onUpdate();
        });
    };

    const loadCity = (city) => {
      const id = String(city.id),
        cached = cache.get(id);
      if (cached && now() - cached.at < ttl) return;
      if (pending.has(id)) return;
      if (failed.has(id) && now() - failed.get(id) < retryAfter) return;
      pending.add(id);
      fetchJson(forecastUrl(city.lat, city.lng))
        .then((raw) => {
          const byDay = parseForecast(raw);
          cache.set(id, { at: now(), byDay });
          failed.delete(id);
        })
        .catch(() => {
          failed.set(id, now());
        })
        .finally(() => {
          pending.delete(id);
          onUpdate();
        });
    };

    const show = (city, open = false) => {
      const id = String(city.id);
      if (!book) {
        if (bookState === "failed" && now() - bookFailedAt < retryAfter) return "";
        loadBook();
        return "";
      }
      const thresholds = book.cities[id];
      if (!thresholds) return "";
      const title =
        '<h2 class="near">' +
        t("Vento e quedas de energia", "Wind and power outages") +
        "</h2>";
      const cached = cache.get(id);
      if (!cached || now() - cached.at >= ttl) {
        if (failed.has(id) && now() - failed.get(id) < retryAfter) {
          return (
            title +
            '<p id="outageWarn">' +
            t("Previsão indisponível agora.", "Forecast unavailable right now.") +
            "</p>"
          );
        }
        loadCity(city);
        return (
          title +
          '<p id="outageWarn">' +
          t("Carregando previsão de vento…", "Loading wind forecast…") +
          "</p>"
        );
      }
      try {
        const result = evaluate(thresholds, cached.byDay, now());
        return renderResult(id, book.year, result, { t, locale, ext, open });
      } catch {
        return (
          title +
          '<p id="outageWarn">' +
          t("Previsão indisponível agora.", "Forecast unavailable right now.") +
          "</p>"
        );
      }
    };

    return { show };
  };

  window.geowatchOutageWarning.test = {
    parseConfig,
    forecastUrl,
    brazilDate,
    parseForecast,
    evaluate,
    renderResult,
  };
})();
