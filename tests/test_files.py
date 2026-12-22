"""atlas/files.py: joins from other tables in a GeoPackage (7 Dec, the BRO soil map), and the monthly refresh going
past a spec that fails, keeping that spec's old copy."""
import json

import geopandas as gpd
import pandas as pd
import pyogrio
import pytest
import yaml
from shapely.geometry import box

from atlas import files


def _gpkg(path):
    areas = gpd.GeoDataFrame({"maparea_id": ["a1", "a2", "a3"]},
                             geometry=[box(5, 52, 5.01, 52.01), box(5.02, 52, 5.03, 52.01), box(5.04, 52, 5.05, 52.01)],
                             crs=4326)
    pyogrio.write_dataframe(areas, path, layer="soilarea")
    links = pd.DataFrame({"maparea_id": ["a1", "a2", "a2", "a3"], "soilunit_code": ["Vc", "Mn15A", "pVb", None],
                          "soilunit_sequencenumber": [0, 0, 1, 0]})
    pyogrio.write_dataframe(links, path, layer="soilarea_soilunit")
    units = pd.DataFrame({"code": ["Vc", "Mn15A", "pVb"], "mainsoilclassification": ["Veengronden", "Zeekleigronden", "Veengronden"]})
    pyogrio.write_dataframe(units, path, layer="soil_units")


SPEC = {
    "id": "t-soil", "title": "t", "publisher": "p", "licence": "CC BY 4.0", "abstract": "a", "source": "s.gpkg",
    "layer": "soilarea",
    "join": [
        {"table": "soilarea_soilunit", "key": "maparea_id", "column": "soilunit_code", "into": "soil_code",
         "where": {"soilunit_sequencenumber": 0}, "first": True},
        {"table": "soil_units", "key": "soil_code", "other_key": "code", "column": "mainsoilclassification",
         "into": "soil_class", "first": True},
        {"table": "soilarea_soilunit", "key": "maparea_id", "column": "soilunit_code", "into": "other_codes",
         "where": {"soilunit_sequencenumber": 1}},
    ],
    "columns": ["maparea_id", "soil_code", "soil_class", "other_codes"],
}


def test_gpkg_layer_and_chained_joins(tmp_path):
    _gpkg(tmp_path / "s.gpkg")
    feats, stats, _ = files.convert(SPEC, tmp_path)
    props = {f["properties"]["maparea_id"]: f["properties"] for f in feats}
    assert props["a1"] == {"maparea_id": "a1", "soil_code": "Vc", "soil_class": "Veengronden"}
    assert props["a2"]["soil_code"] == "Mn15A" and props["a2"]["soil_class"] == "Zeekleigronden"
    assert props["a2"]["other_codes"] == "pVb"
    assert "soil_code" not in props["a3"]  # an area with no unit gets no value, not a guess
    assert stats["rows"] == 3


def test_keep_going_keeps_the_old_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(files, "ROOT", tmp_path)
    (tmp_path / "vocab" / "seeds").mkdir(parents=True)
    old = {"kind": "record", "id": "t-gone", "title": "old copy"}
    (tmp_path / "vocab" / "seeds" / "files.yaml").write_text(yaml.safe_dump({"sources": [old]}))
    src = tmp_path / "src"
    src.mkdir()
    _gpkg(src / "s.gpkg")
    good, gone = tmp_path / "good.yaml", tmp_path / "gone.yaml"
    good.write_text(yaml.safe_dump(SPEC))
    gone.write_text(yaml.safe_dump({**SPEC, "id": "t-gone", "source": "moved.gpkg"}))
    failed = tmp_path / "failed.txt"
    files.main(["--source-dir", str(src), "--failed-file", str(failed), str(gone), str(good)])
    assert failed.read_text().startswith(f"{gone} (conversion failed:")
    recs = {r["id"]: r for r in yaml.safe_load((tmp_path / "vocab" / "seeds" / "files.yaml").read_text())["sources"]}
    assert recs["t-gone"] == old  # untouched
    assert recs["t-soil"]["endpoints"][0]["url"].endswith("t-soil/index.json")
    assert json.loads((tmp_path / "files" / "t-soil" / "index.json").read_text())["count"] == 3


def test_without_failed_file_a_failure_still_stops(tmp_path, monkeypatch):
    monkeypatch.setattr(files, "ROOT", tmp_path)
    (tmp_path / "vocab" / "seeds").mkdir(parents=True)
    gone = tmp_path / "gone.yaml"
    gone.write_text(yaml.safe_dump({**SPEC, "source": "moved.gpkg"}))
    with pytest.raises(Exception):
        files.main(["--source-dir", str(tmp_path), str(gone)])


def test_missing_dates_are_left_out_not_written_as_nat():
    s = pd.Series(pd.to_datetime(["2020-01-01", None]))
    assert [files.clean(v) for v in s] == ["2020-01-01", None]


def test_explode_gives_one_feature_per_part(tmp_path):
    """9 Dec, Peatlands of Wales thickness: one multipolygon per depth value, its parts spread across the country."""
    from shapely.geometry import MultiPolygon
    g = gpd.GeoDataFrame({"Peat_Thick": [40.0, 250.0]},
                         geometry=[MultiPolygon([box(-4, 52, -3.999, 52.001), box(-3, 53, -2.999, 53.001)]),
                                   MultiPolygon([box(-3.5, 52.5, -3.499, 52.501)])], crs=4326)
    pyogrio.write_dataframe(g, tmp_path / "p.gpkg", layer="p")
    spec = {"id": "t-peat", "title": "t", "publisher": "p", "licence": "OGL", "abstract": "a", "source": "p.gpkg",
            "explode": True, "simplify_deg": 0.00001}
    feats, stats, _ = files.convert(spec, tmp_path)
    assert len(feats) == 3 and stats["source_features"] == 2
    assert {f["geometry"]["type"] for f in feats} == {"Polygon"}
    assert sorted(f["properties"]["Peat_Thick"] for f in feats) == [40.0, 40.0, 250.0]
    whole, _, _ = files.convert({**spec, "explode": False}, tmp_path)
    assert len(whole) == 2


@pytest.mark.parametrize("name,personal", [
    ("A B Example", True), ("A. Example", True), ("A & B Example", True), ("Mr John Example & Mrs Jane Example", True),
    ("John Example", True), ("Mary Anne Example", True),
    ("A B Example Ltd", False), ("A B Example & Sons", False), ("John Example Skip Hire", False), ("Mr Skips Limited", False),
    ("Manor Farm", False), ("Hinkley Point", False), ("BT Gillingham", False), ("Mobile Plant", False),
    ("George Green", False), ("Unit 4 John Street", False), ("", False), (None, False),
])
def test_looks_personal(name, personal):
    """9 Dec: only a bare person's name is withheld; anything that says business or place is kept. Invented names."""
    assert files.looks_personal(name) is personal


def test_withheld_names_are_left_out_and_counted():
    df = pd.DataFrame({"lat": [52.0, 52.1], "lon": [-1.0, -1.1], "site": ["A B Example", "Example Quarry"], "ref": ["1", "2"]})
    stats = __import__("collections").defaultdict(int)
    feats = files.rows_to_features(df, {"withhold_personal_names": ["site"]}, stats)
    assert "site" not in feats[0]["properties"] and feats[0]["properties"]["ref"] == "1"
    assert feats[1]["properties"]["site"] == "Example Quarry" and stats["names_withheld"] == 1


def test_lookup_names_a_column_and_exclude_keeps_only_listed_ids(tmp_path):
    """9 Dec, conservation areas gap-filler: keep only the councils Historic England has no data for, and name them
    (Planning Data gives organisation-entity, an id)."""
    g = gpd.GeoDataFrame({"name": ["A", "B", "C", "D"], "organisation-entity": ["195", "42", "278", "195"],
                          "end-date": ["", "", "", "2020-01-01"]},
                         geometry=[box(-1.5, 53.8, -1.49, 53.81), box(-0.3, 51.55, -0.29, 51.56),
                                   box(-0.3, 51.75, -0.29, 51.76), box(-1.5, 53.7, -1.49, 53.71)], crs=4326)
    g.to_file(tmp_path / "ca.geojson", driver="GeoJSON")
    spec = {"id": "t-ca", "title": "t", "publisher": "p", "licence": "OGL", "abstract": "a", "source": "ca.geojson",
            "exclude": {"organisation-entity": "^(?!(?:195|42)$)", "end-date": ".+"},
            "lookup": [{"from": "organisation-entity", "into": "organisation",
                        "values": {195: "Leeds City Council", "42": "London Borough of Brent"}}],
            "simplify_deg": 0.00001}
    feats, stats, _ = files.convert(spec, tmp_path)
    assert sorted(f["properties"]["name"] for f in feats) == ["A", "B"]
    assert stats["excluded"] == 2
    assert {f["properties"]["name"]: f["properties"]["organisation"] for f in feats} == {
        "A": "Leeds City Council", "B": "London Borough of Brent"}


def test_a_copy_records_how_it_was_brought_to_wgs84(tmp_path):
    """12 Dec, Tobler's native request: fetch_features returns the copy's conversion, so each copy records it."""
    g = gpd.GeoDataFrame({"name": ["a"]}, geometry=[box(400000, 300000, 400100, 300100)], crs=27700)
    pyogrio.write_dataframe(g, tmp_path / "bng.gpkg", layer="x")
    spec = {"id": "t-bng", "title": "t", "publisher": "p", "licence": "OGL", "abstract": "a", "source": "bng.gpkg"}
    _, stats, _ = files.convert(spec, tmp_path)
    c = stats["conversion"]
    assert c["from"] == "EPSG:27700" and "OSGB36 to WGS 84" in c["operation"]
    assert isinstance(c["best_available"], bool) and (c["accuracy_m"] is None or c["accuracy_m"] > 0)
    assert stats["simplify_deg"] == 0.0005 and stats["coordinate_decimals"] == 5
    g.to_crs(4326).pipe(pyogrio.write_dataframe, tmp_path / "wgs.gpkg", layer="x")
    _, stats, _ = files.convert({**spec, "source": "wgs.gpkg"}, tmp_path)
    assert stats["conversion"] == "none (the source was in WGS 84)"
    json.dumps(dict(stats))  # goes into index.json as it is


# --- CSV sources and lists without positions (22 Dec: OurAirports, emergency departments) -------------------------

def test_csv_keeps_na_as_a_country_and_excludes_before_counting(tmp_path):
    (tmp_path / "a.csv").write_text("name,type,scheduled_service,iso_country,latitude_deg,longitude_deg\n"
                                    "Eros,small_airport,yes,NA,-22.6,17.1\nOld,closed,yes,GB,56,-3\nStrip,small_airport,no,GB,56,-3\n")
    spec = {"id": "t", "source": "a.csv", "lat_column": "latitude_deg", "lon_column": "longitude_deg",
            "exclude": {"scheduled_service": "^(?!yes$)", "type": "^closed$"}, "columns": ["name", "iso_country"]}
    feats, stats, _ = files.convert(spec, tmp_path)
    assert [f["properties"] for f in feats] == [{"name": "Eros", "iso_country": "NA", "geometry_source": "point"}]
    assert feats[0]["geometry"]["coordinates"] == [17.1, -22.6] and stats["excluded"] == 2


def test_geocode_stops_when_a_row_cannot_be_placed():
    df = pd.DataFrame({"pc": ["EH1 1AA", "ZZ9 9ZZ"]})

    def get(url, data=None):
        if data:
            return {"result": [{"query": q, "result": {"longitude": -3.1, "latitude": 55.9} if q == "EH1 1AA" else None}
                               for q in data["postcodes"]]}
        return None
    g = {"service": "postcodes.io", "postcode": "pc"}
    out = files.geocode(df[:1], g, {}, get)
    assert (out["longitude"].iloc[0], out["latitude"].iloc[0]) == (-3.1, 55.9)
    with pytest.raises(ValueError, match="ZZ9 9ZZ"):
        files.geocode(df, g, {}, get)


def test_geocode_nl_needs_the_register_to_agree_on_the_postcode():
    df = pd.DataFrame({"a": ["Dorpsstraat 1"], "p": ["1234 AB"], "t": ["Ergens"]})
    g = {"service": "pdok", "postcode": "p", "address": "a", "town": "t"}
    hit = {"postcode": "1234AB", "weergavenaam": "x", "centroide_ll": "POINT(5.1 52.1)"}
    assert files.geocode(df, g, {}, lambda u, d=None: {"response": {"docs": [hit]}})["latitude"].iloc[0] == 52.1
    with pytest.raises(ValueError):
        files.geocode(df, g, {}, lambda u, d=None: {"response": {"docs": [{**hit, "postcode": "9999ZZ"}]}})


def test_columns_can_be_renamed_by_position():
    df = files.renamed(pd.DataFrame([[1, 2]], columns=["Long question? ", "b"]), {"rename": {"#0": "q", "b": "c"}})
    assert list(df.columns) == ["q", "c"]
