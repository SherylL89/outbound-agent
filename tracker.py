"""Extended tracker records, keyed imports and client-safe weekly snapshots.

This module never sends mail or grants campaign/contract approval.
"""
import csv, json, math
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from pilot import Pilot, ROOT, stamp
SCHEMAS = {'client_issues': ['issue_id', 'creator_id', 'kind', 'status', 'client_ready', 'discussion', 'impact', 'recommendation', 'decision_needed', 'due_date', 'as_of', 'source'], 'profiles': ['profile_id', 'creator_id', 'platform', 'profile_url', 'followers', 'tier', 'as_of', 'source', 'handle_name'], 'creator_data': ['creator_id', 'region', 'category', 'kol_koc', 'client_update', 'as_of', 'source', 'email_greeting_name', 'shipping_recipient', 'shipping_address', 'shipping_phone', 'address_confirmation_status', 'ring_size', 'ring_size_basis', 'ring_size_confirmation_status', 'sizing_kit_status', 'logistics_source', 'logistics_confirmed_at'], 'packages': ['package_id', 'creator_id', 'scope', 'paid_usage', 'internal_price', 'internal_currency', 'rate_status', 'client_price', 'client_currency', 'estimated_views', 'provided_internal_cpm', 'forecast_basis', 'as_of', 'source', 'ig_reel_quote', 'tiktok_quote', 'youtube_quote', 'youtube_format', 'bundle_quote', 'bundle_platforms', 'other_quotes', 'selection_status', 'selection_evidence'], 'placements': ['placement_id', 'creator_id', 'package_id', 'video', 'profile_id', 'platform', 'utm_url', 'planned_date', 'publish_timezone', 'published_date', 'post_url', 'ad_code', 'publication_status', 'actual_views', 'engagement', 'metrics_as_of', 'source'], 'shipments': ['shipment_id', 'creator_id', 'video', 'carrier', 'tracking_number', 'shipped_date', 'receipt_status', 'received_date', 'source'], 'reviews': ['review_id', 'creator_id', 'video', 'partner_round1', 'partner_round2', 'rights_approval', 'source']}
NUMBERS = {'followers', 'internal_price', 'client_price', 'estimated_views', 'provided_internal_cpm', 'actual_views', 'engagement'}
KEYS = {k: v[0] for k, v in SCHEMAS.items()}
LABELS = {'client_issues': ['Issue ID', 'Creator ID', '事项类型', '状态', '客户可见', '讨论事项/事实', '影响', '解决建议', '待客户决定', '截止日期', '数据截至', '依据'], 'profiles': ['Profile ID', 'Creator ID', '平台', '主页URL', '粉丝数', '红人量级', '数据截至', '来源', 'Creator Handle（账号名）'], 'creator_data': ['Creator ID', '地区', '红人类型', 'KOL/KOC', '客户进展说明', '数据截至', '来源', 'Email Greeting Name（邮件称呼）', 'Shipping recipient', 'Shipping address (full, incl. country/postcode)', 'Shipping phone', 'Address confirmation status', 'Ring size', 'Size basis / Campaign model', 'Ring size confirmation status', 'Sizing kit status', 'Logistics source / evidence', 'Logistics confirmed at'], 'packages': ['Package ID', 'Creator ID', '合作内容/覆盖范围', '付费使用权费用 / 是否包含', '内部价格', '内部币种', '价格阶段', '客户价格', '客户币种', '预估播放量（整包）', '上传内部预估CPM', '预估依据', '数据截至', '来源', 'IG Reel 报价', 'TikTok 报价', 'YouTube 报价', 'YouTube 格式', 'Crosspost / Bundle 报价', 'Bundle 平台', '其他报价 / 待澄清', '方案选择状态', '方案选择依据'], 'placements': ['Placement ID', 'Creator ID', 'Package ID', '视频阶段', 'Profile ID', '发布平台', 'UTM链接', '预计发布时间', '发布时间时区', '实际发布时间', '发布链接', 'Ad Code', '发布状态', '实际播放量', '互动数', '指标截至', '来源'], 'shipments': ['Shipment ID', 'Creator ID', '视频阶段', '承运商', '物流单号', '发货日期', '是否已收到产品', '收货日期', '来源'], 'reviews': ['Review ID', 'Creator ID', '视频阶段', '合作方一审', '合作方二审', '版权方审核', '来源']}
TABS = {'client_issues': 'Client issues', 'profiles': 'Profiles', 'creator_data': 'Creator data', 'packages': 'Packages', 'placements': 'Placements', 'shipments': 'Shipments', 'reviews': 'Reviews'}

class Tracker:

    def __init__(self, pilot):
        self.p = pilot
        self.p.db.execute('CREATE TABLE IF NOT EXISTS tracker_records(kind TEXT,id TEXT,creator TEXT,data TEXT,as_of TEXT,source TEXT,PRIMARY KEY(kind,id))')
        self.p.db.execute('CREATE TABLE IF NOT EXISTS tracker_reports(report_date TEXT PRIMARY KEY,spreadsheet_id TEXT,captured_at TEXT,slack_ts TEXT)')
        self.p.db.commit()

    def record_report(self, report_date, spreadsheet_id, captured_at, slack_ts):
        stamp(captured_at)
        if not all([report_date, spreadsheet_id, slack_ts]):
            raise ValueError('Verified file and Slack receipt required')
        with self.p.tx():
            old = self.p.db.execute('SELECT * FROM tracker_reports WHERE report_date=?', (report_date,)).fetchone()
            if old:
                if old['spreadsheet_id'] != spreadsheet_id:
                    raise ValueError('A snapshot already exists for this date')
                return {'duplicate': True}
            self.p.db.execute('INSERT INTO tracker_reports VALUES(?,?,?,?)', (report_date, spreadsheet_id, captured_at, slack_ts))
            self.p.audit('client_report_recorded', {'date': report_date, 'spreadsheet_id': spreadsheet_id, 'slack_ts': slack_ts})

    def rows(self, kind):
        records = [json.loads(r['data']) for r in self.p.db.execute('SELECT data FROM tracker_records WHERE kind=? ORDER BY id', (kind,))]
        if kind == 'packages':
            for r in records:
                if r.get('selection_status') and r.get('selection_status') not in ('team_selected', 'bundle_default'):
                    r['internal_price'] = None
                    r['client_price'] = None
        if kind == 'packages' and self.p.config.get('client_price_multiplier') is not None:
            for r in records:
                price = r.get('internal_price')
                r['client_price'] = float((Decimal(str(price)) * Decimal(str(self.p.config['client_price_multiplier']))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)) if isinstance(price, (int, float)) and (not isinstance(price, bool)) else None
                r['client_currency'] = r.get('internal_currency', '')
        return records

    def email_greeting(self, creator_id):
        self.p.creator(creator_id)
        record = next((r for r in self.rows('creator_data') if r['creator_id'] == creator_id), {})
        name = str(record.get('email_greeting_name', '')).strip()
        return 'Hi ' + name + ',' if name else 'Hi there,'

    def import_rows(self, kind, rows, source, as_of, commit=False):
        """Dry-run default. Atomic patch import; blanks preserve existing values, zero does not."""
        if kind not in SCHEMAS or not source:
            raise ValueError('Known entity and provenance required')
        stamp(as_of)
        ids = set()
        changes = []
        package_creators = {}
        if kind == 'packages' and self.p.config.get('one_package_per_creator'):
            package_creators = {r['creator']: r['id'] for r in self.p.db.execute("SELECT creator,id FROM tracker_records WHERE kind='packages'")}
        for raw in rows:
            aliases = dict(zip(LABELS[kind], SCHEMAS[kind]))
            r = {aliases.get(k, k): v for k, v in raw.items()}
            if set(r) - set(SCHEMAS[kind]):
                raise ValueError('Unknown or protected columns: ' + str(set(r) - set(SCHEMAS[kind])))
            ident = r.get(KEYS[kind])
            creator = r.get('creator_id')
            if not ident or not creator or ident in ids:
                raise ValueError('Missing or duplicate stable ID')
            ids.add(ident)
            self.p.creator(creator)
            if kind == 'packages' and self.p.config.get('one_package_per_creator'):
                if creator in package_creators and package_creators[creator] != ident:
                    raise ValueError('One Packages row per creator; update existing package ' + package_creators[creator])
                package_creators[creator] = ident
            old = self.p.db.execute('SELECT * FROM tracker_records WHERE kind=? AND id=?', (kind, ident)).fetchone()
            if old and (old['creator'] != creator or stamp(old['as_of']) > stamp(as_of)):
                raise ValueError('Identity conflict or older import')
            data = json.loads(old['data']) if old else {}
            patch = {k: v for k, v in r.items() if v is not None and v != ''}
            for k, v in list(patch.items()):
                if k in NUMBERS:
                    v = float(v)
                    if not math.isfinite(v) or v < 0:
                        raise ValueError('Invalid metric ' + k)
                    patch[k] = v
            data.update(patch)
            if kind == 'packages' and data.get('selection_status'):
                if data['selection_status'] not in ('team_selected', 'bundle_default', 'awaiting_owner', 'needs_quote', 'closed'):
                    raise ValueError('Invalid package selection status')
                if data['selection_status'] in ('team_selected', 'bundle_default') and (not data.get('selection_evidence')):
                    raise ValueError('Team selection requires source evidence')
                if data['selection_status'] not in ('team_selected', 'bundle_default'):
                    data['internal_price'] = None
                    data['client_price'] = None
            if kind == 'client_issues':
                if data.get('kind') not in ('focus', 'risk') or data.get('status') not in ('open', 'resolved'):
                    raise ValueError('Explicit issue kind/status required')
                if data.get('client_ready', 'no') not in ('yes', 'no'):
                    raise ValueError('client_ready must be yes/no')
                if data.get('client_ready') == 'yes' and (not all((data.get(f) for f in ('discussion', 'recommendation', 'decision_needed', 'due_date')))):
                    raise ValueError('Client issue requires facts, recommendation, decision and deadline')
            if kind == 'profiles' and data.get('platform') not in ('Instagram', 'TikTok', 'YouTube', 'Facebook', 'Other'):
                raise ValueError('Normalize platform name')
            if kind in ('placements', 'shipments', 'reviews') and data.get('video') not in ('prelaunch', 'launch'):
                raise ValueError('Explicit video phase required')
            if kind == 'placements':
                for entity, field in [('profiles', 'profile_id'), ('packages', 'package_id')]:
                    if data.get(field):
                        match = self.p.db.execute('SELECT creator FROM tracker_records WHERE kind=? AND id=?', (entity, data[field])).fetchone()
                        if not match or match['creator'] != creator:
                            raise ValueError('Unmatched ' + field)
            if kind == 'shipments':
                if data['video'] != 'launch':
                    raise ValueError('Shipping is launch-only')
                if data.get('tracking_number') is not None:
                    data['tracking_number'] = str(data['tracking_number'])
                if data.get('receipt_status') in ('reported_received', 'verified_received'):
                    signed = self.p.db.execute("SELECT 1 FROM milestones WHERE creator=? AND name='contract_signed' AND status='verified'", (creator,)).fetchone()
                    if not signed or not data.get('tracking_number'):
                        raise ValueError('Receipt needs signed contract and tracking number')
            data['source'] = source
            if 'as_of' in SCHEMAS[kind]:
                data['as_of'] = as_of
            changes.append((kind, ident, creator, json.dumps(data, ensure_ascii=False), as_of, source))
        if commit:
            with self.p.tx():
                self.p.db.executemany('INSERT OR REPLACE INTO tracker_records VALUES(?,?,?,?,?,?)', changes)
                self.p.audit('tracker_import', {'kind': kind, 'ids': list(ids), 'source': source, 'as_of': as_of})
        return {'committed': commit, 'count': len(changes), 'ids': sorted(ids)}

    def seed_pilot(self):
        at = stamp().isoformat()
        for c in self.p.snapshot()['creators']:
            cid = c['id']
            pkg = cid + '-PKG'
            if any((r['creator_id'] == cid for r in self.rows('packages'))):
                continue
            self.import_rows('creator_data', [{'creator_id': cid}], 'Pilot; profile data not provided', at, True)
            self.import_rows('packages', [{'package_id': pkg, 'creator_id': cid, 'scope': 'prelaunch + launch; platforms to be confirmed', 'rate_status': 'unconfirmed'}], 'Pilot; prices not agreed', at, True)
            for phase in ('prelaunch', 'launch'):
                self.import_rows('placements', [{'placement_id': cid + '-' + phase, 'creator_id': cid, 'package_id': pkg, 'video': phase, 'publication_status': 'not_posted'}], 'Pilot planning placeholder; platform not provided', at, True)
                self.import_rows('reviews', [{'review_id': cid + '-' + phase, 'creator_id': cid, 'video': phase, 'partner_round1': 'not_started', 'partner_round2': 'not_started', 'rights_approval': 'not_started'}], 'Pilot; no review reported', at, True)

    def client_rows(self, include_pilot=False):
        creators = {c['id']: c for c in self.p.snapshot()['creators']}
        profiles = {r['profile_id']: r for r in self.rows('profiles')}
        meta = {r['creator_id']: r for r in self.rows('creator_data')}
        packages = {r['package_id']: r for r in self.rows('packages')}
        reviews = {(r['creator_id'], r['video']): r for r in self.rows('reviews')}
        milestones = self.p.snapshot()['milestones']
        seen = set()
        out = []
        for x in sorted(self.rows('placements'), key=lambda x: (x['creator_id'], x['video'] != 'prelaunch', x.get('platform', ''), x['placement_id'])):
            c = creators[x['creator_id']]
            if not include_pilot and (c['batch'] == 'internal-pilot' or not c['roster']):
                continue
            m = meta.get(c['id'], {})
            pr = profiles.get(x.get('profile_id'), {})
            pkg = packages.get(x.get('package_id'), {})
            review = reviews.get((c['id'], x['video']), {})
            first = x.get('package_id') not in seen
            seen.add(x.get('package_id'))

            def milestone(name, scope='campaign'):
                matches = [m for m in milestones if m['creator'] == c['id'] and m['name'] == name and (m['scope'] == scope)]
                if not matches and name in ('nda_signed', 'contract_signed'):
                    matches = [m for m in milestones if m['creator'] == c['id'] and m['name'] == name.replace('_signed', '_reported_signed')]
                return matches[0]['status'] if matches else '未记录'
            shipping = [s for s in self.rows('shipments') if s['creator_id'] == c['id']]
            ship = {'tracking_number': '; '.join((str(r.get('tracking_number', '')) for r in shipping)), 'receipt_status': '; '.join((r.get('receipt_status', '未记录') for r in shipping))} if shipping else {}
            stage = c['stage']
            for label in ['interested', 'rates_received', 'terms_confirmed', 'contract_signed']:
                if any((z['creator'] == c['id'] and z['name'] == label for z in milestones)):
                    stage = label
            out.append([c['id'], c['name'], x['video'], x.get('platform') or pr.get('platform', '待提供'), pr.get('profile_url', ''), pr.get('followers'), pr.get('tier', ''), m.get('kol_koc', ''), m.get('category', ''), m.get('region', ''), stage, pkg.get('package_id', ''), pkg.get('scope', ''), pkg.get('client_price') if first else None, pkg.get('client_currency', ''), pkg.get('estimated_views') if first else None, None, x.get('utm_url', ''), x.get('planned_date', ''), x.get('publish_timezone', ''), x.get('publication_status', 'not_posted'), x.get('published_date', ''), x.get('post_url', ''), x.get('ad_code', ''), x.get('actual_views'), x.get('engagement'), x.get('metrics_as_of', ''), None, '不适用' if x['video'] == 'prelaunch' else ship.get('receipt_status', '未记录'), '' if x['video'] == 'prelaunch' else ship.get('tracking_number', ''), milestone('nda_signed'), milestone('contract_signed'), milestone('script_received', x['video']), milestone('video_received', x['video']), review.get('partner_round1', 'not_started'), review.get('partner_round2', 'not_started'), review.get('rights_approval', 'not_started'), m.get('client_update', '')])
        return out

    def client_summary(self, include_pilot=False):
        snapshot = self.p.snapshot()
        creators = [c for c in snapshot['creators'] if include_pilot or c['batch'] != 'internal-pilot']
        excluded = [c for c in creators if c['stage'] in ('closed', 'cancelled', 'declined')]
        creators = [c for c in creators if c not in excluded]
        stages = ['邀约中', '合作意向确认', '价格与条款协商', '名单待确认', 'NDA / 合同签署', 'Concept 阶段', 'Script / Caption 阶段', 'Video Draft 阶段', '待发布', '已发布']
        counts = [0] * len(stages)
        details = []
        for c in creators:
            placements = [x for x in self.rows('placements') if x['creator_id'] == c['id']]
            milestones = [m for m in snapshot['milestones'] if m['creator'] == c['id']]

            def has(name, scope):
                return any((m['name'] == name and m['scope'] == scope and (m['status'] == 'verified') for m in milestones))
            phase_stages = []
            for phase in sorted({x['video'] for x in placements}):
                posts = [x for x in placements if x['video'] == phase]
                if all((x.get('publication_status') == 'verified_posted' and x.get('post_url') for x in posts)):
                    stage = 9
                elif has('video_approved', phase) and has('caption_approved', phase):
                    stage = 8
                elif has('script_approved', phase):
                    stage = 7
                elif has('concept_approved', phase):
                    stage = 6
                else:
                    stage = 5
                phase_stages.append(stage)
            names = {m['name'] for m in milestones}
            if c['roster']:
                stage = (min(phase_stages) if phase_stages else 5) if has('contract_signed', 'campaign') and has('nda_signed', 'campaign') else 4
            elif has('terms_confirmed', 'campaign'):
                stage = 3
            elif names & {'rates_received', 'rates_confirmed'} or (c.get('last_inbound') and any((x['creator_id'] == c['id'] and (isinstance(x.get('internal_price'), (int, float)) or (x.get('selection_status') == 'awaiting_owner' and any((x.get(k) for k in ('ig_reel_quote', 'tiktok_quote', 'youtube_quote', 'bundle_quote', 'other_quotes'))))) for x in self.rows('packages')))):
                stage = 2
            elif names & {'interested', 'uncertain', 'out_of_office'} or c['stage'] == 'reply_received' or c.get('last_inbound'):
                stage = 1
            else:
                stage = 0
            counts[stage] += 1
            details.append([c['id'], c['name'], stages[stage]])
        ids = {c['id']: c['name'] for c in creators}
        issues = [dict(x, creator_name=ids[x['creator_id']]) for x in self.rows('client_issues') if x['creator_id'] in ids and x.get('status') == 'open' and (x.get('client_ready') == 'yes')]
        return {'total': len(creators), 'stages': list(zip(stages, counts)), 'creators': details, 'issues': issues, 'excluded': [[c['id'], c['name'], '已关闭 / 已取消'] for c in excluded]}

    def internal_tables(self):
        """Readable internal export; derived handles never alter the import schemas."""
        names = {r['id']: r['name'] for r in self.p.db.execute('SELECT id,name FROM creators')}
        owners = {r['id']: self.p.config.get('owners', {}).get(r['owner'], r['owner']) for r in self.p.db.execute('SELECT id,owner FROM creators')}
        tables = {}
        for kind, fields in SCHEMAS.items():
            index = fields.index('creator_id') + 1
            headers = list(LABELS[kind])
            headers.insert(index, 'Creator Handle')
            if kind == 'packages':
                headers.insert(3, 'Owner')
            rows = []
            for record in self.rows(kind):
                row = [record.get(field) for field in fields]
                row.insert(index, names.get(record['creator_id'], ''))
                if kind == 'packages':
                    row.insert(3, owners.get(record['creator_id'], ''))
                rows.append(row)
            tables[TABS[kind]] = {'headers': headers, 'rows': rows, 'derived_columns': ['Creator Handle'] + (['Owner', '客户价格', '客户币种'] if kind == 'packages' else [])}
        return tables

    def export(self, directory, include_pilot=False):
        dest = Path(directory)
        dest.mkdir(parents=True, exist_ok=True)
        obj = {'as_of': stamp().isoformat(), 'preview': include_pilot, 'headers': CLIENT_HEADERS, 'rows': self.client_rows(include_pilot), 'tables': self.internal_tables()}
        obj['summary'] = self.client_summary(include_pilot)
        (dest / 'tracker-export.json').write_text(json.dumps(obj, ensure_ascii=False, indent=2))
        return str(dest / 'tracker-export.json')
CLIENT_HEADERS = ['Creator ID', '红人', '视频阶段', '平台', '主页URL', '粉丝数', '红人量级', 'KOL/KOC', '红人类型', '地区', '合作阶段', 'Package ID', '合作内容', '客户价格（整包仅首行）', '币种', '预估播放量（整包）', '预估CPM', 'UTM链接', '预计发布时间', '时区', '是否已发布', '实际发布时间', '发布链接', 'Ad Code', '实际播放量', '互动数', '指标截至', '实际CPM（整包）', '是否已收到产品', '物流单号', 'NDA情况', '合同情况', '是否回传文稿', '是否回传视频草稿', '合作方一审', '合作方二审', '版权方审核', '当前进展']
