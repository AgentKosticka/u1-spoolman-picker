import sys,tempfile,unittest
from unittest.mock import patch,Mock
from pathlib import Path
sys.path.insert(0,'package/files')
import service
from catalogue import HEADER
from test_inventory import roll
with patch.dict(sys.modules,{'spoolman.spool_candidates':Mock(),'spoolman.filament_info':Mock()}):
    import worker

class Recovery(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.data=dict(tools=[None,None,4,5],exists=[True]*4,state='standby')
    def test_disconnect(self):
        with patch.object(worker,'root',self.root),patch.object(worker,'state',return_value=self.data),patch.object(worker,'tags',return_value={}),patch.object(worker,'recover_once'),patch.object(worker,'markers',return_value={}),patch.object(worker,'inventory',side_effect=[[roll(7)],OSError(),[roll(7),roll(8)]]):
            for offline,count in [(0,1),(1,1),(0,2)]:
                worker.refresh()
                frame=(self.root/'view2-0').read_bytes()
                self.assertEqual(HEADER.unpack_from(frame)[1::2][:2],(offline,count))
    def test_recovery(self):
        records={'0':{'VENDOR':'Snapmaker'},'2':{'VENDOR':'Snapmaker'}}
        with patch.object(worker,'is_untagged_filament',side_effect=lambda x:not x):
            self.assertEqual(worker.recovery_targets(self.data,records),[0])
            self.assertEqual(worker.recovery_targets(dict(self.data,state='printing'),records),[])
    def test_crash_latch(self):
        with patch.object(service,'FAILURES',self.root/'count'),patch.object(service,'note') as note,patch.object(service,'running',return_value=False):
            service.record_crash()
            service.record_crash()
            service.start()
            self.assertIn('repeated',note.call_args.args[0])
