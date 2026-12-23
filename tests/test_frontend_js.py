import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSC_PATH = '/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc'


def _find_jsc():
    if os.path.exists(JSC_PATH):
        return JSC_PATH
    return shutil.which('jsc')


class TestFrontendJSAndDOM(unittest.TestCase):
    def test_all_js_files_syntax_and_runtime(self):
        jsc = _find_jsc()
        if not jsc:
            self.skipTest('JavaScriptCore (jsc) not available on this host')

        js_files = sorted(
            list((ROOT / 'static' / 'js').glob('*.js'))
            + list((ROOT / 'docs' / 'js').glob('*.js'))
        )
        self.assertGreater(len(js_files), 8)

        for path in js_files:
            source = path.read_text(encoding='utf-8')
            check_script = f"new Function({source!r});"
            with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as tf:
                tf.write(check_script)
                tmp_path = tf.name
            try:
                res2 = subprocess.run([jsc, tmp_path], capture_output=True, text=True)
                self.assertEqual(res2.returncode, 0, f'JS syntax error in {path}: {res2.stderr}')
            finally:
                os.unlink(tmp_path)

        # Runtime execution test for SkillZenApp (static/js/main.js) & GitHub Pages portal (docs/js/portal.js)
        harness = f"""
        const elements = {{}};
        function makeEl(id) {{
          return {{
            id: id || '',
            innerHTML: '',
            textContent: '',
            value: '',
            checked: false,
            disabled: false,
            dataset: {{}},
            style: {{}},
            children: [],
            classList: {{
              _set: new Set(),
              add(c) {{ this._set.add(c); }},
              remove(c) {{ this._set.delete(c); }},
              toggle(c, force) {{ if (force === undefined) {{ if (this._set.has(c)) this._set.delete(c); else this._set.add(c); }} else if (force) this._set.add(c); else this._set.delete(c); }},
              contains(c) {{ return this._set.has(c); }}
            }},
            addEventListener() {{}},
            appendChild(c) {{ this.children.push(c); }},
            querySelector() {{ return makeEl(); }},
            querySelectorAll() {{ return []; }},
            scrollIntoView() {{}},
            setAttribute() {{}},
          }};
        }}
        var window = {{
          location: {{ origin: 'https://skillzen-ai.vercel.app', search: '', hash: '#home', href: '' }},
          scrollTo() {{}},
          addEventListener() {{}},
          dispatchEvent() {{}},
          SkillZenUI: {{
            escapeHtml: (s) => String(s ?? ''),
            safeUrl: (u) => u || '#',
            toast: () => {{}},
            animateValue: () => {{}}
          }},
          api: {{
            getAllSkills: async () => ({{
              technical_categories: {{ 'Software, AI & Data': {{ 'AI': ['Machine Learning', 'Generative AI'] }} }},
              technical_skills: ['Machine Learning', 'Generative AI'],
              programming_languages: ['Python', 'SQL'],
              non_technical_skills: ['Communication'],
              track_presets: [{{ id: 'ai_data', label: 'AI & Data', cgpa: 8.2, sgpa: 8.4, technical_skills: ['Machine Learning'], programming_languages: ['Python'], non_technical_skills: ['Communication'], domain: 'Software, AI & Data' }}]
            }}),
            getStudentMe: async () => ({{ authenticated: false }}),
            trackCompanyView: async () => ({{}}),
          }},
          chartManager: {{ createRadarChart() {{}}, createDoughnutChart() {{}}, createBarChart() {{}}, createLineChart() {{}} }},
        }};
        var document = {{
          readyState: 'complete',
          documentElement: {{ setAttribute() {{}} }},
          body: makeEl('body'),
          createElement: (tag) => makeEl(tag),
          getElementById: (id) => (elements[id] = elements[id] || makeEl(id)),
          querySelector: (sel) => (sel === '[data-step="1"]' ? makeEl('step1') : makeEl(sel)),
          querySelectorAll: () => [],
          addEventListener() {{}},
        }};
        var localStorage = {{ _m: {{}}, getItem(k) {{ return this._m[k] || null; }}, setItem(k,v) {{ this._m[k]=String(v); }} }};
        var getComputedStyle = () => ({{ getPropertyValue: () => '#4f46e5' }});
        var CustomEvent = function(n, o) {{ this.name = n; this.detail = o && o.detail; }};
        var ChartManager = function() {{ return window.chartManager; }};
        var URL = function(u) {{ this.protocol = 'https:'; this.href = String(u); }};

        load({str(ROOT / 'static' / 'js' / 'main.js')!r});
        const app = new SkillZenApp();
        app.allSkills = {{
          technical_categories: {{ 'Software, AI & Data': {{ 'AI': ['Machine Learning', 'Generative AI'] }} }},
          technical_skills: ['Machine Learning', 'Generative AI'],
          programming_languages: ['Python', 'SQL'],
          non_technical_skills: ['Communication'],
          track_presets: [{{ id: 'ai_data', label: 'AI & Data', cgpa: 8.2, sgpa: 8.4, technical_skills: ['Machine Learning'], programming_languages: ['Python'], non_technical_skills: ['Communication'], domain: 'Software, AI & Data' }}]
        }};
        app.trackPresets = app.allSkills.track_presets;
        app.applyTrackPreset('ai_data', false);
        const sampleRec = {{
          company: {{ id: 1, name: 'Sarvam AI Labs', location: 'Bangalore', min_cgpa: 7.5, stipend_range: '35,000', vtu_approved: true, apply_url: 'https://vtu.internyet.in/companies' }},
          eligible: true,
          scores: {{
            total_score: 80.5,
            semantic_similarity: 76.0,
            cgpa_score: 82.0,
            technical_score: 75.0,
            language_score: 100.0,
            soft_skills_score: 85.0,
            tech_skills_matched: ['Machine Learning'],
            tech_skills_missing: ['Generative AI'],
            lang_matched: ['Python'],
            lang_missing: ['SQL']
          }},
          gap_analysis: {{ recommendation: 'Strong fit', estimated_improvement_time: '2-4 weeks', priority_actions: [{{ priority: 'HIGH', action: 'Learn Generative AI', impact: '+15%', skill: 'Generative AI', has_learning_path: true }}] }}
        }};
        app.recommendations = [sampleRec];
        const cardHtml = app.createCompanyCard(sampleRec, 0);
        if (!cardHtml.includes('Sarvam AI Labs') || !cardHtml.includes('+ Generative AI')) {{
          throw new Error('createCompanyCard output missing expected content');
        }}
        app.renderResults({{ matched_companies: 1, eligible_companies: 1, top_score: 80.5, ai_engine: 'TF-IDF', pagination: {{ page: 1, total_pages: 1, total_items: 1, has_next: false, has_prev: false }} }});
        app.recalculateWhatIf(0);

        // Now verify docs/js/data.js + docs/js/portal.js execute cleanly
        load({str(ROOT / 'docs' / 'js' / 'data.js')!r});
        if (!window.SKILLZEN_SEED || !window.SKILLZEN_SEED.companies || window.SKILLZEN_SEED.companies.length < 15) {{
          throw new Error('docs/js/data.js missing companies');
        }}
        if (!window.SKILLZEN_SEED.trackPresets || window.SKILLZEN_SEED.trackPresets.length < 5) {{
          throw new Error('docs/js/data.js missing trackPresets');
        }}
        load({str(ROOT / 'docs' / 'js' / 'portal.js')!r});
        print('JS_RUNTIME_OK');
        """
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False) as tf:
            tf.write(harness)
            harness_path = tf.name
        try:
            run_res = subprocess.run([jsc, harness_path], capture_output=True, text=True)
            self.assertEqual(run_res.returncode, 0, f'JS runtime failed:\n{run_res.stderr}\n{run_res.stdout}')
            self.assertIn('JS_RUNTIME_OK', run_res.stdout)
        finally:
            os.unlink(harness_path)


if __name__ == '__main__':
    unittest.main()
