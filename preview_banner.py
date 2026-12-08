"""Run from the bundle root: python preview_banner.py --size 40"""
import argparse
import sys
from branding.banner import print_banner

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size', type=int, choices=(32,40,48), default=40)
    parser.add_argument('--force-color', action='store_true', help='Override TTY detection for testing')
    parser.add_argument('--version', default='0.4.0-dev')
    parser.add_argument('--nodes', type=int, default=2)
    parser.add_argument('--failed', type=int, default=0)
    args = parser.parse_args()
    print_banner(version=args.version, node_count=args.nodes, failed_count=args.failed,
                 size=args.size, force_color=args.force_color)
